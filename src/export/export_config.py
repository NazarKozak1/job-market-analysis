# src/export/export_config.py
from src.config import ROOT_DIR

# GitHub Pages can serve the site from /docs on the main branch; data/ itself is gitignored
EXPORT_DIR = ROOT_DIR / "docs" / "data"

# search scope (region, Berufsfeld) is read from the dlt config, so meta.json always matches ingestion
DLT_CONFIG_FILE = ROOT_DIR / "src" / "ingestion" / ".dlt" / "config.toml"

SOURCE_NAME = "Bundesagentur für Arbeit – Jobsuche API"
SOURCE_URL = "https://jobsuche.api.bund.dev/"

# filters applied in dbt int_jobs; keep in sync if they change there
EMPLOYMENT_SCOPE = "full-time employment (ARBEIT, Vollzeit)"
PERIOD_DAYS = 30

# the long tail is invisible on charts and only bloats the file
MIN_SKILL_JOBS = 3
