# src/transformation/extraction/extract.py
import logging

import ollama
from pydantic import BaseModel, Field, ValidationError

logger = logging.getLogger(__name__)

# When the input does not fit into num_ctx, Ollama silently cuts it to about HALF of num_ctx
# (measured on Ollama 0.40: num_ctx=256 -> 130 tokens, 512 -> 258). So an input that reaches
# half of num_ctx is treated as truncated. Inputs that are really that long are failed too;
# raise NUM_CTX in the config and run update_sources to retry them.
TRUNCATION_RATIO = 0.5


class ExtractionError(Exception):
    """A problem with one job only (unparsable or invalid LLM response, truncated input).
    The pipeline marks the job as failed and moves on to the next one."""


class LLMExtractionResult(BaseModel):
    """Answer schema: Ollama constrains the model output to this JSON schema.

    NOTE: the schema is part of prompt_version (see load_prompt in extraction_pipeline.py),
    so changing it here starts a new run even if the prompt text stays the same.
    """
    skills: list[str] = Field(description="Technical hard skills mentioned in the job description")


class SkillExtractor:
    """Extracts raw skills from job descriptions with a local LLM via Ollama."""

    def __init__(self, model_name: str, prompt_text: str, temperature: float, num_ctx: int, num_predict: int,
                 timeout: float):
        self.model_name = model_name
        self.prompt_text = prompt_text
        self.temperature = temperature
        self.num_ctx = num_ctx
        self.num_predict = num_predict
        self.client = ollama.Client(timeout=timeout)

    def extract(self, description: str) -> tuple[str, ...]:
        """Returns the skills found in the description.

        Raises ExtractionError for problems with this job only.
        Connection errors and timeouts are not caught: they stop the run.
        """
        response = self.client.chat(
            model=self.model_name,
            messages=[
                {"role": "system", "content": self.prompt_text},
                {"role": "user", "content": description},
            ],
            format=LLMExtractionResult.model_json_schema(),
            options={"temperature": self.temperature, "num_ctx": self.num_ctx, "num_predict": self.num_predict},
        )

        if response.done_reason == "length":
            raise ExtractionError(f"Answer hit num_predict={self.num_predict} tokens (model probably looped)")

        if response.prompt_eval_count and response.prompt_eval_count >= self.num_ctx * TRUNCATION_RATIO:
            raise ExtractionError(
                f"Input probably truncated: {response.prompt_eval_count} prompt tokens, num_ctx={self.num_ctx}"
            )

        content = response.message.content
        try:
            result = LLMExtractionResult.model_validate_json(content)
        except ValidationError as e:
            raise ExtractionError(f"Invalid LLM response: {e.errors()[0]['msg']}; raw: {content[:300]!r}") from e

        skills = tuple(skill.strip() for skill in result.skills if skill.strip())
        return skills
