# src/transformation/normalisation/normalisation_config.py
from pathlib import Path

NORMALISATION_DIR = Path(__file__).resolve().parent

# Multilingual embedding model served by Ollama (`ollama pull bge-m3`).
# Chosen for German + English skill names; no "query:" prefixes needed (unlike e5).
EMBEDDING_MODEL = "bge-m3"
EMBED_BATCH_SIZE = 64
REQUEST_TIMEOUT = 300

# Cosine similarity needed to merge a group into an existing canonical skill.
# Tested on run 1601213a: 0.80/0.85 merge different products (GitHub -> GitLab,
# Windows Server -> Windows); 0.90 merges mostly vendor prefixes and plurals.
SIMILARITY_THRESHOLD = 0.90

# Manual fixes applied after clustering, always win (see the file header).
OVERRIDES_FILE = NORMALISATION_DIR / "skill_overrides.csv"
