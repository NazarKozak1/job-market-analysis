# src/collectors/base.py
import logging
from pathlib import Path
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from src.utils.io import load_json, save_json


class BaseCollector(ABC):
    """Abstract base class for job data collection with caching support."""
    source_name = "unknown"

    def __init__(self,
                 cached_file:Path=None,
                 use_cache:bool=False,
                 raw_dir: Optional[Path]=None,
        ):
        self.logger = logging.getLogger(self.__class__.__name__)
        self.use_cache = use_cache
        self.cached_file = Path(cached_file) if cached_file is not None else None
        self.raw_dir = Path(raw_dir) if raw_dir is not None else None

        if self.raw_dir:
            self.raw_dir.mkdir(parents=True, exist_ok=True)

    def collect(self) -> List[Dict[str, Any]]:
        """Abstract base class for job data collection with caching support."""
        self.logger.info("Starting data collection...")
        if self.use_cache and self.cached_file is not None and self.cached_file.exists():
            self.logger.info(f"Using cached data from {self.cached_file}")
            data = load_json(self.cached_file)
            if data is not None:
                return data

        data = self._collect_internal()

        if data and self.cached_file:
            save_json(data, self.cached_file)

        return data

    @abstractmethod
    def _collect_internal(self) -> List[Dict[str, Any]]:
        """Specific scraping logic to be implemented by child classes."""
        pass
