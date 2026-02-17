# src/utils/io.py
import json
from pathlib import Path
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)


def save_json(data: List[Dict[str, Any]], path: Path):
    """Saves a list of dictionaries to a JSON file with UTF-8 encoding."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)

        path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8"
        )
        logger.info(f"Saved {len(data)} items to {path}")
    except Exception as e:
        logger.error(f"Failed to save JSON to {path}: {e}")


def load_json(path: Path):
    """Loads data from a JSON file, returns None if file is missing or invalid."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            logger.info(f"Loaded data from {path}")
            return data
    except FileNotFoundError:
        logger.warning(f"File not found: {path}")
        return None
    except Exception as e:
        logger.error(f"Failed to load JSON from {path}: {e}")
        return None
