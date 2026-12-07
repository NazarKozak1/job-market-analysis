# src/ingestion/ingestion_pipeline.py
from src.ingestion.ba import ba
from src.utils import setup_logging
from src.config import DATA_DIR
import logging
import dlt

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
