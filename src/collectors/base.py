# src/collectors/base.py
import logging
from datetime import datetime
from pathlib import Path
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from src.config import PARSED_DATA_DIR
from src.models import JobItem
from src.utils.io import load_json, save_json
from src.utils.safe_file_naming import safe_filename


class BaseCollector(ABC):
    """Abstract base class for job data collection with caching support.

    Each scrape is saved as a new file:
    PARSED_DATA_DIR / <source_name> / <keywords>__<timestamp>.json
    With use_cache=True the newest file for the same keywords is reused.
    """
    source_name = "unknown"

    def __init__(self,
                 keywords: str,
                 use_cache: bool = False,
                 raw_dir: Optional[Path] = None,
        ):
        self.logger = logging.getLogger(self.__class__.__name__)
        self.keywords = keywords
        self.use_cache = use_cache
        self.raw_dir = Path(raw_dir) if raw_dir is not None else None

        self.safe_keywords = safe_filename(keywords)
        self.cache_folder = PARSED_DATA_DIR / self.source_name
        self.cache_file: Optional[Path] = None  # set in collect() when a scrape runs

        self._ensure_dir(self.cache_folder, "cache")
        if self.raw_dir:
            self._ensure_dir(self.raw_dir, "raw")

    def _ensure_dir(self, path: Path, purpose: str) -> None:
        """Creates a directory; logs the context and re-raises if that fails."""
        try:
            path.mkdir(parents=True, exist_ok=True)
        except OSError as e:
            self.logger.error(f"Cannot create {purpose} directory '{path}': {e}")
            raise

    def _find_latest_cache(self) -> Optional[Path]:
        """Returns the newest cache file for these keywords, or None if there is none.

        "__" never occurs inside safe_keywords (safe_filename collapses repeated
        underscores), so the pattern cannot match files of other keywords such as
        "senior_<keywords>". The timestamp format sorts chronologically by name.
        """
        files = sorted(self.cache_folder.glob(f"{self.safe_keywords}__*.json"))
        return files[-1] if files else None

    def _new_cache_path(self) -> Path:
        """Builds the path for a new cache file stamped with the current time."""
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        return self.cache_folder / f"{self.safe_keywords}__{timestamp}.json"

    def collect(self) -> List[Dict[str, Any]]:
        """Returns cached data if enabled and available, otherwise scrapes and caches it."""
        self.logger.info("Starting data collection...")
        if self.use_cache:
            cached_file = self._find_latest_cache()
            if cached_file is not None:
                self.logger.info(f"Using cached data from {cached_file}")
                data = load_json(cached_file)
                if data is not None:
                    return data
            else:
                self.logger.warning(f"No cache file was found for '{self.keywords}', scraping instead")

        self.cache_file = self._new_cache_path()
        job_items = self._collect_internal()
        data = [job.to_dict() for job in job_items]

        if data:
            save_json(data, self.cache_file)

        return data

    @abstractmethod
    def _collect_internal(self) -> List[JobItem]:
        """Specific scraping logic to be implemented by child classes.

        Must return JobItem objects; collect() converts them to dicts.
        """
        pass
