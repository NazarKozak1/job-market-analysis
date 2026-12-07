# src/transformation/transformation_pipeline.py
"""Transformation step: dbt build -> LLM skill extraction -> skill normalisation -> dbt build.

Console:  python -m src.transformation.transformation_pipeline [--mode MODE]
Code:     from src.transformation.transformation_pipeline import main; main("new_sources")
"""
from pathlib import Path
from typing import get_args
import argparse
import logging
import os
import shutil
import subprocess
import sys

from src.config import DATA_DIR
from src.transformation.extraction import extraction_config as cfg
from src.transformation.extraction.extraction_pipeline import Mode, run_extraction
from src.transformation.normalisation.normalisation_pipeline import run_normalisation
from src.utils import setup_logging

logger = logging.getLogger(__name__)

DBT_DIR = Path(__file__).resolve().parent / "dbt"
DEFAULT_MODE: Mode = "update_sources"


SKILLS_TAG = "tag:clean_skills"   # models built on extraction/normalisation tables


def run_dbt(*selection: str) -> None:
    """Runs `dbt build` with optional selection args (e.g. "--exclude", SKILLS_TAG).
    Raises if any model fails, so later steps never run on stale marts.

    dbt runs in a SUBPROCESS: in-process dbtRunner keeps its DuckDB connection open
    until Python exits, which locked the database file for the whole extraction run.
    """
    dbt = shutil.which("dbt", path=str(Path(sys.executable).parent)) or "dbt"
    env = {**os.environ, "DBT_DUCKDB_PATH": str(DATA_DIR / "jobs.duckdb")}
    command = [dbt, "build", "--no-use-colors", "--project-dir", str(DBT_DIR), "--profiles-dir", str(DBT_DIR),
               *selection]

    logger.info(f"Starting dbt build {' '.join(selection)}".strip())
    result = subprocess.run(command, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    for line in result.stdout.splitlines():
        logger.info(f"dbt | {line}")
    for line in result.stderr.splitlines():
        logger.warning(f"dbt | {line}")

    if result.returncode != 0:
        raise RuntimeError(f"dbt build failed with exit code {result.returncode}")
    logger.info("dbt build finished")


def main(mode: Mode = DEFAULT_MODE) -> None:
    logger.info(f"Starting transformation: mode={mode}")
    # skill models are excluded first: on the very first run their source tables do not exist yet
    run_dbt("--exclude", SKILLS_TAG)    # marts_jobs for extraction
    run_extraction(mode=mode, model_name=cfg.MODEL_NAME, prompt_file=cfg.PROMPT_FILE)
    run_normalisation()
    run_dbt("--select", SKILLS_TAG)     # marts_clean_skills on top of extraction/normalisation tables
    logger.info("Transformation finished")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run dbt, LLM skill extraction and skill normalisation.")
    parser.add_argument(
        "--mode",
        choices=get_args(Mode),
        default=DEFAULT_MODE,
        help=f"extraction run mode (default: {DEFAULT_MODE})",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    log_path = setup_logging("transformation")
    logger.info(f"Logging to {log_path}")
    main(args.mode)
