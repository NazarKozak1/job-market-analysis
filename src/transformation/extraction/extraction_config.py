# src/transformation/extraction/extraction_config.py
from pathlib import Path

EXTRACTION_DIR = Path(__file__).resolve().parent
PROMPTS_DIR = EXTRACTION_DIR / "prompts"

MODEL_NAME = "qwen3:30b-instruct"
PROMPT_FILE = PROMPTS_DIR / "prompt_ver3.txt"

# LLM call settings
TEMPERATURE = 0.0
NUM_CTX = 8192            # prompt + description must fit, otherwise Ollama silently cuts the input
NUM_PREDICT = 1024        # max answer tokens; the model sometimes loops (repeats skills) until stopped
REQUEST_TIMEOUT = 300    # seconds; a hanging request stops the run (it stays pending)
