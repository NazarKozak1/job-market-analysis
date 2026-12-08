# src/export/export_pipeline.py
"""Exports aggregated marts to static JSON files for the GitHub Pages dashboard.

Only aggregates and map points are exported: job descriptions contain personal data
(recruiter names, emails, phone numbers) and never leave the local database.

Console:  python -m src.export.export_pipeline
"""
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any
import json
import logging
import tomllib

import duckdb

from src.config import DATA_DIR
from src.export import export_config as cfg
from src.utils import setup_logging

logger = logging.getLogger(__name__)

DB_PATH = DATA_DIR / "jobs.duckdb"


def _rows(con: duckdb.DuckDBPyConnection, sql: str, params: list | None = None) -> list[dict[str, Any]]:
    cursor = con.execute(sql, params or [])
    columns = [c[0] for c in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]


def _json_default(value: Any) -> Any:
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    raise TypeError(f"Not JSON serialisable: {type(value).__name__}")


def _write(name: str, data: Any, compact: bool = False) -> None:
    path = cfg.EXPORT_DIR / name
    layout = {"separators": (",", ":")} if compact else {"indent": 2}   # compact for the big point list
    path.write_text(json.dumps(data, ensure_ascii=False, default=_json_default, **layout), encoding="utf-8")
    logger.info(f"Exported {path.relative_to(cfg.EXPORT_DIR.parent.parent)}")


def build_meta(con: duckdb.DuckDBPyConnection) -> dict[str, Any]:
    """Where the data comes from, how fresh it is and what it covers."""
    with cfg.DLT_CONFIG_FILE.open("rb") as f:
        ba_config = tomllib.load(f)["sources"]["ba"]

    data_as_of = con.execute("SELECT max(inserted_at) FROM raw._dlt_loads WHERE status = 0").fetchone()[0]
    return {
        "source": cfg.SOURCE_NAME,
        "source_url": cfg.SOURCE_URL,
        "data_as_of": data_as_of,                               # last successful dlt load
        "generated_at": datetime.now(timezone.utc),
        "scope": {
            "region": ba_config["location"],
            "job_field": ba_config["job_field"],
            "employment": cfg.EMPLOYMENT_SCOPE,
            "period_days": cfg.PERIOD_DAYS,
        },
    }


def _field_filter(alias: str = "") -> str:
    """WHERE condition for one Berufsfeld; the parameter is NULL for all fields together."""
    return f"(CAST(? AS VARCHAR) IS NULL OR {alias}job_field = ?)"


def build_overview(con: duckdb.DuckDBPyConnection, field: str | None) -> dict[str, Any]:
    """Headline numbers for the dashboard cards (counts; shares are job_count-based)."""
    overview = _rows(con, f"""
        SELECT
            count(*)                                                        AS job_count,
            -- employer_id is NULL for some jobs; fall back to the name to count them too
            count(DISTINCT coalesce(employer_id, employer_name))            AS employer_count,
            count(*) FILTER (WHERE remote_work_percentage = 100)            AS remote_jobs,
            count(*) FILTER (WHERE remote_work_percentage BETWEEN 1 AND 99) AS hybrid_jobs,
            -- BA leaves homeofficeprozent empty for ~96% of jobs: that means "not stated", not "office"
            count(*) FILTER (WHERE coalesce(remote_work_percentage, 0) = 0) AS remote_not_stated_jobs,
            count(*) FILTER (WHERE is_work_agency)                          AS work_agency_jobs,
            count(payment_year)                                             AS jobs_with_payment,
            median(payment_year)                                            AS median_payment_year
        FROM main.marts_jobs
        WHERE {_field_filter()}
    """, [field, field])[0]

    overview |= _rows(con, f"""
        SELECT
            count(*)                AS jobs_with_skills,
            round(avg(n_skills), 1) AS avg_skills_per_job
        FROM (
            SELECT s.job_id, count(*) AS n_skills
            FROM main.int_job_skills s JOIN main.marts_jobs j ON j.job_id = s.job_id
            WHERE {_field_filter("j.")}
            GROUP BY s.job_id
        )
    """, [field, field])[0]
    return overview


def build_skills(con: duckdb.DuckDBPyConnection, field: str | None) -> list[dict[str, Any]]:
    # same numbers as marts_clean_skills, but per Berufsfeld; job_share is of the jobs in that field
    return _rows(con, f"""
        WITH jobs AS (SELECT * FROM main.marts_jobs WHERE {_field_filter()})
        SELECT
            s.canonical_skill                                       AS skill,
            count(*)                                                AS job_count,
            round(count(*) / (SELECT count(*) FROM jobs), 4)        AS job_share,
            count(j.payment_year)                                   AS jobs_with_payment,
            median(j.payment_year)                                  AS median_payment_year
        FROM main.int_job_skills s JOIN jobs j ON j.job_id = s.job_id
        GROUP BY s.canonical_skill
        HAVING count(*) >= ?
        ORDER BY job_count DESC, skill
    """, [field, field, cfg.MIN_SKILL_JOBS])


def build_occupations(con: duckdb.DuckDBPyConnection, field: str | None) -> list[dict[str, Any]]:
    """Most common Hauptberufe (BA occupation of the posting)."""
    return _rows(con, f"""
        WITH jobs AS (SELECT * FROM main.marts_jobs WHERE {_field_filter()})
        SELECT
            occupation,
            count(*)                                                AS job_count,
            round(count(*) / (SELECT count(*) FROM jobs), 4)        AS job_share
        FROM jobs
        WHERE occupation IS NOT NULL
        GROUP BY occupation
        ORDER BY job_count DESC, occupation
        LIMIT ?
    """, [field, field, cfg.TOP_OCCUPATIONS])


def build_locations(con: duckdb.DuckDBPyConnection) -> list[dict[str, Any]]:
    # map points only, no job_id: the static map needs nothing else; job_field lets the page filter them
    return _rows(con, """
        SELECT l.latitude, l.longitude, l.town, j.job_field
        FROM main.marts_locations l JOIN main.marts_jobs j ON j.job_id = l.job_id
        ORDER BY l.town
    """)


def by_field(con: duckdb.DuckDBPyConnection, fields: list[str], build) -> dict[str, Any]:
    """{"all": ..., "<Berufsfeld>": ...} for every searched field."""
    return {cfg.ALL_FIELDS_KEY: build(con, None)} | {f: build(con, f) for f in fields}


def run_export(db_path: Path = DB_PATH) -> None:
    """Rewrites all JSON files in EXPORT_DIR from the current marts."""
    cfg.EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(db_path), read_only=True) as con:
        meta = build_meta(con)
        fields = meta["scope"]["job_field"]
        _write("meta.json", meta)
        _write("overview.json", by_field(con, fields, build_overview))
        _write("skills.json", by_field(con, fields, build_skills))
        _write("occupations.json", by_field(con, fields, build_occupations))
        _write("locations.json", build_locations(con), compact=True)


if __name__ == "__main__":
    log_path = setup_logging("export")
    logger.info(f"Logging to {log_path}")
    run_export()
