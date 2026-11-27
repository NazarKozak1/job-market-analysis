# src/config.py
from pathlib import Path

# Anchored to this file (not the current working directory),
# so paths are correct no matter where the script is launched from.
ROOT_DIR = Path(__file__).resolve().parent.parent
PARSED_DATA_DIR = ROOT_DIR / "data" / "parsed_data"
