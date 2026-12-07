# src/ingestion/ingestion_pipeline.py
from pathlib import Path
import logging
import os

# dlt looks for .dlt/config.toml and secrets.toml in the CURRENT working directory;
# point it to this folder so the pipeline also works when launched from the project root.
INGESTION_DIR = Path(__file__).resolve().parent
os.environ.setdefault("DLT_PROJECT_DIR", str(INGESTION_DIR))

import dlt

from src.config import DATA_DIR
from src.ingestion.ba import ba
from src.utils import setup_logging

logger = logging.getLogger(__name__)


def main():
    logger.info("Starting data collection")

    pipeline = dlt.pipeline(
        pipeline_name="job_data_collection",
        destination=dlt.destinations.duckdb(DATA_DIR / "jobs.duckdb"),
        dataset_name="raw",
    )

    sources = [ba()]

    try:
        pipeline.run(sources)
    except Exception:
        logger.exception("Error occurred at ingestion step")
        raise


if __name__ == "__main__":
    log_path = setup_logging("ingestion")
    logger.info(f"Logging to {log_path}")
    main()
