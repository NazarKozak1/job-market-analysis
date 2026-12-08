# src/transformation/extraction/db.py
from contextlib import contextmanager
from pathlib import Path
from typing import Iterable, Iterator, NamedTuple
from uuid import UUID
import logging

import duckdb

from src.config import DATA_DIR

logger = logging.getLogger(__name__)

DB_PATH = DATA_DIR / "jobs.duckdb"
SCHEMA = "extraction"
JOBS_TABLE = "main.marts_jobs"


class Job(NamedTuple):
    job_id: str
    description: str
    description_hash: str


@contextmanager
def connect(db_path: Path = DB_PATH) -> Iterator[duckdb.DuckDBPyConnection]:
    """Opens a short-lived connection, so the database file is not locked
    for dbt or notebooks during a long extraction run."""
    con = duckdb.connect(str(db_path))
    try:
        yield con
    finally:
        con.close()


def create_tables(db_path: Path = DB_PATH) -> None:
    """Creates the extraction schema and its tables if they do not exist yet."""
    with connect(db_path) as con:
        con.execute(f"CREATE SCHEMA IF NOT EXISTS {SCHEMA}")

        # one row per extraction run (model + prompt version)
        con.execute(f"""
            CREATE TABLE IF NOT EXISTS {SCHEMA}.runs (
                run_id            UUID        PRIMARY KEY,
                model_name        VARCHAR     NOT NULL,
                prompt_version    VARCHAR     NOT NULL,  -- md5 of the prompt text
                prompt_file_name  VARCHAR     NOT NULL,  -- for humans only, not used to find runs
                created_at        TIMESTAMPTZ NOT NULL DEFAULT current_timestamp,
                last_update_date  TIMESTAMPTZ NOT NULL DEFAULT current_timestamp,
                run_status        VARCHAR     NOT NULL
                    CHECK (run_status IN ('pending', 'completed'))
            )
        """)

        # one row per processed version of a job within a run
        con.execute(f"""
            CREATE TABLE IF NOT EXISTS {SCHEMA}.run_jobs (
                run_id            UUID        NOT NULL REFERENCES {SCHEMA}.runs (run_id),
                job_id            VARCHAR     NOT NULL,
                description_hash  VARCHAR     NOT NULL,
                job_status        VARCHAR     NOT NULL
                    CHECK (job_status IN ('success', 'failed')),
                date_processed    TIMESTAMPTZ NOT NULL DEFAULT current_timestamp,
                error             VARCHAR,
                PRIMARY KEY (run_id, job_id, description_hash)
            )
        """)

        # skills extracted from one processed job version
        con.execute(f"""
            CREATE TABLE IF NOT EXISTS {SCHEMA}.raw_skills (
                run_id            UUID        NOT NULL,
                job_id            VARCHAR     NOT NULL,
                description_hash  VARCHAR     NOT NULL,
                raw_skill         VARCHAR     NOT NULL,
                PRIMARY KEY (run_id, job_id, description_hash, raw_skill),
                FOREIGN KEY (run_id, job_id, description_hash)
                    REFERENCES {SCHEMA}.run_jobs (run_id, job_id, description_hash)
            )
        """)

    logger.info(f"Extraction tables are ready in schema '{SCHEMA}'")


def create_run(model_name: str, prompt_version: str, prompt_file_name: str, db_path: Path = DB_PATH) -> UUID:
    """Registers a new pending run and returns its generated run_id."""
    with connect(db_path) as con:
        row = con.execute(f"""
            INSERT INTO {SCHEMA}.runs (run_id, model_name, prompt_version, prompt_file_name, last_update_date, run_status)
            VALUES (uuid(), ?, ?, ?, now(), 'pending')
            RETURNING run_id
        """, [model_name, prompt_version, prompt_file_name]).fetchone()

    return row[0]


def get_jobs_to_process(run_id: UUID, db_path: Path = DB_PATH) -> list[Job]:
    """Returns job versions from marts_jobs that have no successful result in this run yet.

    For a new run this is every job. The hash is computed here, in SQL,
    and must be passed on unchanged when saving the result.
    """
    with connect(db_path) as con:
        rows = con.execute(f"""
            WITH jobs AS (
                SELECT job_id, job_description, md5(job_description) AS description_hash
                FROM {JOBS_TABLE}
            )
            SELECT j.job_id, j.job_description, j.description_hash
            FROM jobs j
            WHERE NOT EXISTS (
                SELECT 1
                FROM {SCHEMA}.run_jobs r
                WHERE r.run_id           = ?
                  AND r.job_id           = j.job_id
                  AND r.description_hash = j.description_hash
                  AND r.job_status       = 'success'
            )
        """, [run_id]).fetchall()

    return [Job(*row) for row in rows]


def save_success(run_id: UUID, job: Job, skills: Iterable[str], db_path: Path = DB_PATH) -> None:
    """Marks the job version as processed and stores its skills in one transaction."""
    unique_skills = set(skills)  # raw_skill is part of the primary key

    with connect(db_path) as con:
        con.begin()
        try:
            con.execute(f"""
                INSERT INTO {SCHEMA}.run_jobs (run_id, job_id, description_hash, job_status, date_processed, error)
                VALUES (?, ?, ?, 'success', now(), NULL)
                ON CONFLICT DO UPDATE SET
                    job_status     = excluded.job_status,
                    date_processed = now(),
                    error          = NULL
            """, [run_id, job.job_id, job.description_hash])

            if unique_skills:
                con.executemany(f"""
                    INSERT INTO {SCHEMA}.raw_skills (run_id, job_id, description_hash, raw_skill)
                    VALUES (?, ?, ?, ?)
                """, [(run_id, job.job_id, job.description_hash, skill) for skill in unique_skills])

            con.commit()
        except Exception:
            con.rollback()
            raise


def save_failed(run_id: UUID, job: Job, error: str, db_path: Path = DB_PATH) -> None:
    """Marks the job version as failed, keeping the error text for debugging."""
    with connect(db_path) as con:
        con.execute(f"""
            INSERT INTO {SCHEMA}.run_jobs (run_id, job_id, description_hash, job_status, date_processed, error)
            VALUES (?, ?, ?, 'failed', now(), ?)
            ON CONFLICT DO UPDATE SET
                job_status     = excluded.job_status,
                date_processed = now(),
                error          = excluded.error
        """, [run_id, job.job_id, job.description_hash, error])


def find_last_run(model_name: str, prompt_version: str, status: str, db_path: Path = DB_PATH) -> UUID | None:
    """Returns the newest run with this model, prompt version and status, or None."""
    with connect(db_path) as con:
        row = con.execute(f"""
            SELECT run_id
            FROM {SCHEMA}.runs
            WHERE model_name     = ?
              AND prompt_version = ?
              AND run_status     = ?
            ORDER BY created_at DESC
            LIMIT 1
        """, [model_name, prompt_version, status]).fetchone()

    return row[0] if row else None


def touch_run(run_id: UUID, db_path: Path = DB_PATH) -> None:
    """Sets last_update_date to now when an existing run is picked up again."""
    with connect(db_path) as con:
        con.execute(f"UPDATE {SCHEMA}.runs SET last_update_date = now() WHERE run_id = ?", [run_id])


def complete_run(run_id: UUID, db_path: Path = DB_PATH) -> None:
    """Marks the run as completed."""
    with connect(db_path) as con:
        con.execute(f"""
            UPDATE {SCHEMA}.runs
            SET run_status = 'completed', last_update_date = now()
            WHERE run_id = ?
        """, [run_id])
