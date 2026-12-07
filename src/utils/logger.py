# src/utils/logger.py
from datetime import datetime
from pathlib import Path
from typing import Optional
import logging
import sys

from src.config import LOGS_DIR


def setup_logging(run_name: Optional[str] = None, level: int = logging.DEBUG) -> Optional[Path]:
    """Configures global logging to the console and, if run_name is given,
    to a new file per run: logs/<run_name>/<run_name>_<timestamp>.log.

    Returns the path of the log file, or None if logging goes to the console only.
    """
    formatter = logging.Formatter("%(asctime)s | %(name)s | %(levelname)s | %(message)s")
    handlers: list[logging.Handler] = [logging.StreamHandler(sys.stdout)]
    file_handler = None
    log_path = None

    if run_name:
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        log_path = LOGS_DIR / run_name / f"{run_name}_{timestamp}.log"
        log_path.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_path, encoding="utf-8")
        handlers.append(file_handler)

    for handler in handlers:
        handler.setFormatter(formatter)

    logging.basicConfig(level=level, handlers=handlers, force=True)

    _attach_to_dlt_logger(file_handler)

    # third-party noise: dlt makes HTTP calls through requests/urllib3, ollama through httpx/httpcore
    for noisy in ("urllib3", "requests", "httpx", "httpcore"):
        logging.getLogger(noisy).setLevel(logging.WARNING)

    return log_path


def _attach_to_dlt_logger(file_handler: Optional[logging.Handler]) -> None:
    """dlt logs through its own "dlt" logger with propagate=False, so its records
    never reach the root handlers. Write them to our log file directly.

    dlt (re)initializes this logger on its own and puts its formatter on the first
    handler, so a stderr handler is kept in first place for dlt's console output.
    """
    dlt_logger = logging.getLogger("dlt")
    for handler in dlt_logger.handlers[:]:
        if isinstance(handler, logging.FileHandler):  # left over from a previous setup_logging call
            dlt_logger.removeHandler(handler)
            handler.close()

    if not dlt_logger.handlers:
        dlt_logger.addHandler(logging.StreamHandler())
    if file_handler:
        dlt_logger.addHandler(file_handler)
