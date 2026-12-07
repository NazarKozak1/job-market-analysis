# src/transformation/transformation_pipeline.py
"""Transformation step: dbt models first, then LLM skill extraction.

Console:  python -m src.transformation.transformation_pipeline [--mode MODE]
Code:     from src.transformation.transformation_pipeline import main; main("new_sources")
"""
from pathlib import Path
from typing import get_args
import argparse
import logging
import os

from dbt.cli.main import dbtRunner

from src.config import DATA_DIR
from src.transformation.extraction import extraction_config as cfg
from src.transformation.extraction.extraction_pipeline import Mode, run_extraction
from src.utils import setup_logging

logger = logging.getLogger(__name__)

DBT_DIR = Path(__file__).resolve().parent / "dbt"
DEFAULT_MODE: Mode = "update_sources"


def run_dbt() -> None:
    """Builds all dbt models. Raises if any model fails, so extraction never runs on stale marts."""
    os.environ["DBT_DUCKDB_PATH"] = str(DATA_DIR / "jobs.duckdb")
    logger.info("Starting dbt build")

    result = dbtRunner().invoke(["build", "--project-dir", str(DBT_DIR), "--profiles-dir", str(DBT_DIR)])

    if not result.success:
        raise RuntimeError("dbt build failed, extraction skipped") from result.exception
    logger.info("dbt build finished")


def main(mode: Mode = DEFAULT_MODE) -> None:
    logger.info(f"Starting transformation: mode={mode}")
    run_dbt()
    run_extraction(mode=mode, model_name=cfg.MODEL_NAME, prompt_file=cfg.PROMPT_FILE)
    logger.info("Transformation finished")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run dbt models, then LLM skill extraction.")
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
