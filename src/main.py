# src/main.py
"""Full ELT run: dlt ingestion -> dbt + LLM skill extraction + skill normalisation -> JSON export.

Console:  python -m src.main [--mode MODE]
"""
from typing import get_args
import argparse
import logging

from src.export.export_pipeline import run_export
from src.ingestion.ingestion_pipeline import main as run_ingestion
from src.transformation.extraction.extraction_pipeline import Mode
from src.transformation.transformation_pipeline import DEFAULT_MODE, main as run_transformation
from src.utils import setup_logging

logger = logging.getLogger(__name__)


def main(mode: Mode = DEFAULT_MODE) -> None:
    logger.info(f"Starting full pipeline: extraction mode={mode}")
    run_ingestion()
    run_transformation(mode)
    run_export()
    logger.info("Full pipeline finished. Commit and push docs/data/ to update the GitHub Pages dashboard")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run ingestion, then transformation (dbt, extraction, normalisation).")
    parser.add_argument(
        "--mode",
        choices=get_args(Mode),
        default=DEFAULT_MODE,
        help=f"extraction run mode (default: {DEFAULT_MODE})",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    log_path = setup_logging("pipeline")
    logger.info(f"Logging to {log_path}")
    main(args.mode)
