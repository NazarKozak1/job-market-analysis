# src/transformation/normalisation/normalisation_pipeline.py
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable
from uuid import UUID
import csv
import logging
import time

import numpy as np
import ollama

from src.transformation.extraction import db as extraction_db
from src.transformation.extraction import extraction_config as extraction_cfg
from src.transformation.extraction.extraction_pipeline import load_prompt
from src.transformation.normalisation import db
from src.transformation.normalisation import normalisation_config as cfg
from src.transformation.normalisation.clean import clean_skill

logger = logging.getLogger(__name__)


def get_source_run() -> UUID:
    """Returns the latest COMPLETED extraction run for the model and prompt from
    extraction_config (same run update_sources would continue).

    A pending run is never used: its skills cover only part of the jobs.
    """
    _, prompt_version = load_prompt(extraction_cfg.PROMPT_FILE)
    run_id = extraction_db.find_last_run(extraction_cfg.MODEL_NAME, prompt_version, "completed")
    if run_id is None:
        raise RuntimeError(
            f"No completed extraction run for model={extraction_cfg.MODEL_NAME}, "
            f"prompt={extraction_cfg.PROMPT_FILE.name} (version {prompt_version}); run extraction first"
        )
    logger.info(f"Normalising skills of extraction run {run_id}")
    return run_id


@dataclass
class SkillGroup:
    """Raw skills that share the same clean_skill() key."""
    key: str
    name: str                                         # most frequent raw variant, used for display and embedding
    job_count: int                                    # distinct jobs mentioning any variant
    raw_skills: set[str] = field(default_factory=set)


def group_skills(mentions: Iterable[tuple[str, str]]) -> list[SkillGroup]:
    """Groups (job_id, raw_skill) pairs by clean_skill() key, most frequent group first.

    job_count counts distinct jobs, so a job listing both "Office365" and
    "Office 365" is counted once.
    """
    jobs_by_key: dict[str, set[str]] = defaultdict(set)
    variants_by_key: dict[str, Counter] = defaultdict(Counter)

    for job_id, raw_skill in mentions:
        key = clean_skill(raw_skill)
        if not key:
            continue
        jobs_by_key[key].add(job_id)
        variants_by_key[key][raw_skill] += 1

    groups = []
    for key, variants in variants_by_key.items():
        # most frequent variant wins; ties -> shorter, then alphabetical (stable result between runs)
        name = min(variants, key=lambda v: (-variants[v], len(v), v))
        groups.append(SkillGroup(key, name, len(jobs_by_key[key]), set(variants)))

    groups.sort(key=lambda g: (-g.job_count, g.name))
    logger.info(f"Grouped {sum(len(g.raw_skills) for g in groups)} raw skills into {len(groups)} groups")
    return groups


def embed_groups(groups: list[SkillGroup]) -> np.ndarray:
    """Returns one L2-normalised embedding per group name (row i = groups[i]),
    so a dot product of two rows is their cosine similarity."""
    client = ollama.Client(timeout=cfg.REQUEST_TIMEOUT)
    names = [g.name for g in groups]
    vectors = []
    for start in range(0, len(names), cfg.EMBED_BATCH_SIZE):
        batch = names[start:start + cfg.EMBED_BATCH_SIZE]
        vectors.extend(_embed_with_retry(client, batch))

    embeddings = np.array(vectors, dtype=np.float32)
    embeddings /= np.linalg.norm(embeddings, axis=1, keepdims=True)
    logger.info(f"Embedded {len(names)} skill groups with {cfg.EMBEDDING_MODEL}")
    return embeddings


def _embed_with_retry(client: ollama.Client, batch: list[str], attempts: int = 3) -> list[list[float]]:
    # the first request can fail while Ollama is still loading the model
    for attempt in range(1, attempts + 1):
        try:
            return client.embed(model=cfg.EMBEDDING_MODEL, input=batch).embeddings
        except ollama.ResponseError as e:
            if attempt == attempts:
                raise
            logger.warning(f"Embedding request failed (attempt {attempt}/{attempts}), retrying: {e}")
            time.sleep(5)


def cluster_groups(groups: list[SkillGroup], embeddings: np.ndarray) -> dict[str, str]:
    """Greedy clustering, most frequent group first. Returns {group key: canonical name}.

    Each group joins the most similar canonical skill if the cosine similarity
    is >= SIMILARITY_THRESHOLD, otherwise it becomes a canonical skill itself.
    Because frequent groups come first, the common name wins ("Microsoft Azure" -> "Azure").
    """
    canonical_rows: list[int] = []
    canonical_by_key: dict[str, str] = {}

    for i, group in enumerate(groups):
        if canonical_rows:
            similarities = embeddings[canonical_rows] @ embeddings[i]
            best = int(np.argmax(similarities))
            if similarities[best] >= cfg.SIMILARITY_THRESHOLD:
                canonical_by_key[group.key] = groups[canonical_rows[best]].name
                continue
        canonical_rows.append(i)
        canonical_by_key[group.key] = group.name

    merged = len(groups) - len(canonical_rows)
    logger.info(f"Clustered {len(groups)} groups into {len(canonical_rows)} canonical skills ({merged} merged)")
    return canonical_by_key


def load_overrides(overrides_file: Path = cfg.OVERRIDES_FILE) -> dict[str, str]:
    """Reads skill_overrides.csv into {clean_skill(raw_skill): canonical_skill}.
    Keys go through clean_skill(), so one row covers "MS-Teams" and "MS Teams"."""
    if not overrides_file.exists():
        return {}
    with overrides_file.open(encoding="utf-8", newline="") as f:
        return {clean_skill(row["raw_skill"]): row["canonical_skill"].strip() for row in csv.DictReader(f)}


def apply_overrides(groups: list[SkillGroup], canonical_by_key: dict[str, str],
                    overrides: dict[str, str]) -> list[tuple[str, str]]:
    """Returns (raw_skill, canonical_skill) for every raw variant. Overrides always win:
    - the group's own key is in the file -> its value ("Windows 365" stays "Windows 365");
    - otherwise its canonical skill is in the file -> the whole cluster follows
      ("Azure AD" -> "Microsoft Entra ID" also renames everything merged into "Azure AD").
    """
    skill_map = []
    for group in groups:
        canonical = canonical_by_key[group.key]
        canonical = overrides.get(group.key) or overrides.get(clean_skill(canonical)) or canonical
        skill_map.extend((raw, canonical) for raw in group.raw_skills)
    return skill_map


def run_normalisation() -> None:
    """Builds normalisation.skill_map from the latest completed extraction run."""
    run_id = get_source_run()
    groups = group_skills(db.get_skill_mentions(run_id))
    if not groups:
        logger.warning(f"No skills in run {run_id}, skill_map not changed")
        return

    canonical_by_key = cluster_groups(groups, embed_groups(groups))
    overrides = load_overrides()
    skill_map = apply_overrides(groups, canonical_by_key, overrides)

    db.save_skill_map(run_id, skill_map)
    canonical_count = len({canonical for _, canonical in skill_map})
    logger.info(
        f"Saved skill_map: {len(skill_map)} raw skills -> {canonical_count} canonical "
        f"({len(overrides)} overrides from {cfg.OVERRIDES_FILE.name})"
    )
