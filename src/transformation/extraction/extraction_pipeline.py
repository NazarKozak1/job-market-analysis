# src/transformation/extraction/extraction_pipeline.py
from pathlib import Path
from typing import Literal
from uuid import UUID
import hashlib
import json
import logging

from src.transformation.extraction import db
from src.transformation.extraction import extraction_config as cfg
from src.transformation.extraction.extract import ExtractionError, LLMExtractionResult, SkillExtractor

logger = logging.getLogger(__name__)

Mode = Literal["new_sources", "start_from_last_checkpoint", "update_sources"]


def load_prompt(prompt_file: Path) -> tuple[str, str]:
    """Reads the prompt once and returns (prompt_text, prompt_version).

    prompt_version is the md5 of the prompt text PLUS the answer schema
    (LLMExtractionResult in extract.py): the schema changes the answers too,
    so editing either one starts a new run instead of mixing results in an old one.
    """
    prompt_text = prompt_file.read_text(encoding="utf-8").strip()
    schema = json.dumps(LLMExtractionResult.model_json_schema(), sort_keys=True)
    prompt_version = hashlib.md5((prompt_text + schema).encode("utf-8")).hexdigest()
    return prompt_text, prompt_version


def run_extraction(mode: Mode, model_name: str, prompt_file: Path) -> None:
    """Runs skill extraction for jobs from marts_jobs in the given mode."""
    prompt_text, prompt_version = load_prompt(prompt_file)
    logger.info(
        f"Starting extraction: mode={mode}, model={model_name}, "
        f"prompt={prompt_file.name} (version {prompt_version})"
    )

    extractor = SkillExtractor(
        model_name=model_name,
        prompt_text=prompt_text,
        temperature=cfg.TEMPERATURE,
        num_ctx=cfg.NUM_CTX,
        num_predict=cfg.NUM_PREDICT,
        timeout=cfg.REQUEST_TIMEOUT,
    )
    db.create_tables()

    if mode == "new_sources":
        new_sources(extractor, prompt_version, prompt_file.name)
    elif mode == "start_from_last_checkpoint":
        start_from_last_checkpoint(extractor, prompt_version)
    elif mode == "update_sources":
        update_sources(extractor, prompt_version)


def new_sources(extractor: SkillExtractor, prompt_version: str, prompt_file_name: str) -> None:
    """Starts a new run and processes every job from marts_jobs."""
    run_id = db.create_run(extractor.model_name, prompt_version, prompt_file_name)
    logger.info(f"Created new run {run_id}")
    process_jobs(run_id, extractor)


def start_from_last_checkpoint(extractor: SkillExtractor, prompt_version: str) -> None:
    """Continues the newest pending (interrupted) run with this model and prompt version.
    Does nothing if there is none."""
    run_id = db.find_last_run(extractor.model_name, prompt_version, "pending")
    if run_id is None:
        logger.warning(
            f"No pending run for model={extractor.model_name}, prompt_version={prompt_version}; nothing to continue"
        )
        return

    logger.info(f"Continuing pending run {run_id}")
    db.touch_run(run_id)
    process_jobs(run_id, extractor)


def update_sources(extractor: SkillExtractor, prompt_version: str) -> None:
    """Adds new and changed jobs (and retries failed ones) to the newest completed run
    with this model and prompt version."""
    run_id = db.find_last_run(extractor.model_name, prompt_version, "completed")
    if run_id is None:
        raise RuntimeError(
            f"No completed run for model={extractor.model_name}, prompt_version={prompt_version} to update; "
            f"start one with mode 'new_sources'"
        )

    logger.info(f"Updating completed run {run_id}")
    db.touch_run(run_id)
    process_jobs(run_id, extractor)


def process_jobs(run_id: UUID, extractor: SkillExtractor) -> None:
    """Processes every job version without a successful result in this run,
    then marks the run as completed. Shared by all modes.

    Only ExtractionError is handled here; any other exception (Ollama or DB
    unavailable) stops the run and leaves it pending.
    """
    jobs = db.get_jobs_to_process(run_id)
    if not jobs:
        logger.warning(f"No jobs to process for run {run_id}")
    else:
        logger.info(f"Jobs to process: {len(jobs)}")

    failed_count = 0
    for i, job in enumerate(jobs, start=1):
        try:
            extracted_skills = extractor.extract(job.description)
        except ExtractionError as e:
            # problem with this job only: mark it and go on
            logger.warning(f"[{i}/{len(jobs)}] Extraction failed for job {job.job_id}: {e}")
            db.save_failed(run_id, job, str(e))
            failed_count += 1
            continue

        db.save_success(run_id, job, extracted_skills)
        logger.debug(f"[{i}/{len(jobs)}] job {job.job_id}: {len(extracted_skills)} skills")

    db.complete_run(run_id)
    logger.info(f"Run {run_id} completed: {len(jobs) - failed_count} succeeded, {failed_count} failed")
