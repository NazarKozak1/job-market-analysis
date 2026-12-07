# src/transformation/normalisation/db.py
from pathlib import Path
from typing import Iterable
from uuid import UUID

from src.transformation.extraction.db import DB_PATH, JOBS_TABLE, SCHEMA as EXTRACTION_SCHEMA, connect

SCHEMA = "normalisation"


def get_skill_mentions(run_id: UUID, db_path: Path = DB_PATH) -> list[tuple[str, str]]:
    """Returns (job_id, raw_skill) pairs of the run, only for the CURRENT version
    of each job: the description hash must match the one in marts_jobs, so skills
    of old descriptions and of jobs that left marts_jobs are not counted."""
    with connect(db_path) as con:
        return con.execute(f"""
            SELECT s.job_id, s.raw_skill
            FROM {EXTRACTION_SCHEMA}.raw_skills AS s
            JOIN {JOBS_TABLE} AS j
              ON j.job_id = s.job_id
             AND md5(j.job_description) = s.description_hash
            WHERE s.run_id = ?
        """, [run_id]).fetchall()


def save_skill_map(run_id: UUID, skill_map: Iterable[tuple[str, str]], db_path: Path = DB_PATH) -> None:
    """Replaces normalisation.skill_map with (raw_skill, canonical_skill) rows in one transaction.

    The whole table is rebuilt every time: normalisation takes under a minute,
    so there is nothing to resume or update incrementally.
    """
    rows = [(raw, canonical, run_id) for raw, canonical in skill_map]
    with connect(db_path) as con:
        con.begin()
        try:
            con.execute(f"CREATE SCHEMA IF NOT EXISTS {SCHEMA}")
            con.execute(f"""
                CREATE OR REPLACE TABLE {SCHEMA}.skill_map (
                    raw_skill       VARCHAR NOT NULL PRIMARY KEY,
                    canonical_skill VARCHAR NOT NULL,
                    run_id          UUID    NOT NULL    -- extraction run the map was built from
                )
            """)
            if rows:
                con.executemany(f"INSERT INTO {SCHEMA}.skill_map VALUES (?, ?, ?)", rows)
            con.commit()
        except Exception:
            con.rollback()
            raise
