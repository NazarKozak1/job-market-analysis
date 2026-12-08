# IT Jobs in Bavaria: an ELT pipeline with LLM skill extraction

An end-to-end data pipeline that loads every full-time IT job posting in Bavaria from the German Federal
Employment Agency (BA), extracts the required skills with a local LLM, and publishes the results as a
static dashboard.

**Live dashboard:** [English](https://nazarkozak1.github.io/job-market-analysis/?lang=en) ·
[Deutsch](https://nazarkozak1.github.io/job-market-analysis/?lang=de)

[![Dashboard](docs/assets/dashboard.png)](https://nazarkozak1.github.io/job-market-analysis/?lang=en)

| | |
| :--- | :--- |
| Job postings | ~4,000 per run, from 4 IT occupational fields (*Berufsfelder*, KldB 2010 group 43) |
| Skills | ~6,900 raw LLM skill names merged into ~5,800 canonical skills |
| Cost to run | €0: public API, local models, DuckDB, GitHub Pages |

## Architecture

```mermaid
flowchart LR
    API[BA Jobsuche API] -->|dlt, SCD2| RAW[(DuckDB<br/>raw)]
    RAW -->|dbt| MARTS[staging → intermediate → marts]
    MARTS -->|job descriptions| LLM[LLM extraction<br/>Ollama qwen3]
    LLM --> NORM[Skill normalisation<br/>bge-m3 embeddings]
    NORM -->|dbt| SKILLS[skill marts]
    SKILLS --> JSON[static JSON export]
    JSON --> WEB[D3 dashboard<br/>GitHub Pages]
```

One command runs the pipeline: `python -m src.main`. It runs ingestion, then dbt, extraction,
normalisation, dbt again, and finally the export.

## Pipeline metrics

From the logs and database of the run on 8 Dec 2026, on a desktop with an NVIDIA RTX 2070 SUPER (8 GB GPU):

| Stage | Volume | Time |
| :--- | :--- | :--- |
| Ingestion (dlt) | 4 searches, details for ~3,300 new postings | 4.7 min; 33 s on a rerun with nothing new |
| dbt | 10 models and 28 data tests, built twice per run | ~7 s per build |
| LLM extraction | 3,989 postings, 25,800 skill mentions | median 3.1 s per posting (p90 5.5 s) |
| Normalisation | 6,913 raw names → 5,808 canonical skills | 1.3 min (embeddings 57 s) |
| Export | 5 JSON files, ~1 MB | < 1 s |

- **Extraction success rate:** 99.3% (28 of 3,989 postings failed and are retried on the next run).
- **Incremental refresh:** ~1,100 new postings were processed end to end in 1.5 h; already extracted
  postings are skipped.
- **History:** 11 loads since 30 Nov 2026 produced 8,527 SCD2 versions of 5,987 postings.

## Engineering decisions

- **Incremental ingestion with history.** dlt loads search results as SCD2, so closed or changed postings
  keep their history. Job details are fetched only for new or changed postings (tracked in dlt state).
- **Layered dbt models.** Staging renames and types the raw API data. The intermediate layer filters to
  full-time employment and a 30-day window anchored to the last load, so it never depends on the run date.
  Marts serve the export. Data tests (unique and not-null keys, accepted job fields, relationships between
  models) run inside `dbt build`, so a broken model stops the pipeline before anything is exported.
- **Idempotent, resumable LLM extraction.** Every result is keyed by job and an md5 hash of its description,
  and each job is committed on its own. A crash loses at most one job. Reruns process only new or changed
  descriptions and retry failures.
- **Versioned prompts.** A run is identified by model + md5 of the prompt and the answer schema. Changing the
  prompt starts a new run instead of mixing results. Ollama constrains the answer to a Pydantic JSON schema.
- **Skill normalisation without a hand-made dictionary.** Skill names are embedded with `bge-m3`
  (multilingual: German and English postings) and merged by cosine similarity. The 0.90 threshold was chosen
  by inspecting merges: 0.85 already merged GitHub into GitLab. A small CSV of overrides handles the rest.
- **Personal data stays local.** Job descriptions contain recruiter names and phone numbers. Only aggregates
  and map points are exported; descriptions never leave the local database.
- **No backend.** The dashboard is static HTML + D3 reading pre-computed JSON. It supports filtering by field,
  English/German via `?lang=`, and fits on one screen.

## Stack

| Layer | Tools |
| :--- | :--- |
| Ingestion | dlt (REST client, pagination, SCD2 merge) |
| Storage | DuckDB |
| Transformation | dbt-duckdb, SQL |
| LLM | Ollama: `qwen3:30b-instruct` for extraction, `bge-m3` for embeddings; Pydantic for the schema |
| Dashboard | D3.js, plain HTML/CSS, GitHub Pages |
| Tooling | Python 3.13, uv |

## Run it locally

Requirements: [uv](https://docs.astral.sh/uv/) and [Ollama](https://ollama.com/). An 8 GB GPU is enough:
`qwen3:30b-instruct` is a mixture-of-experts model (~3B active parameters), and Ollama keeps the part that
doesn't fit in VRAM in system RAM.

```bash
git clone https://github.com/NazarKozak1/job-market-analysis.git
cd job-market-analysis
uv sync
cp src/ingestion/.dlt/secrets.toml.example src/ingestion/.dlt/secrets.toml   # public BA API key
ollama pull qwen3:30b-instruct && ollama pull bge-m3

uv run python -m src.main --mode new_sources   # first run: extract skills for all jobs
uv run python -m src.main                       # later runs: only new or changed jobs
```

The region and occupational fields are set in `src/ingestion/.dlt/config.toml`. The dashboard data is written
to `docs/data/`. To view it, run `python -m http.server` in `docs/`.

## Repository layout

```
src/
  ingestion/        dlt source for the BA API + config
  transformation/
    dbt/            staging, intermediate, marts
    extraction/     LLM skill extraction, prompts, run bookkeeping
    normalisation/  embeddings, clustering, manual overrides
  export/           marts -> JSON for the dashboard
  main.py           full pipeline entry point
docs/               dashboard (GitHub Pages) and its data
eda/                archive: notebook from v1 of this project (scraped Data Scientist postings)
```

## Limitations

- Salary is stated in only ~20% of postings, so salary figures are shown only for skills with
  at least 12 stated salaries.
- 1–2% of descriptions make the model repeat itself until the token limit. These postings are marked as
  failed and retried on the next run.
- About 20% of postings yield no skills: the model found no technical requirements in their descriptions.
- Remote work is not stated in ~95% of postings, so the remote share is a lower bound.

## Data and license

Job data: [Bundesagentur für Arbeit, Jobsuche API](https://jobsuche.api.bund.dev/). The data remains subject
to the BA's terms; this repository publishes only aggregates.

Code: [MIT](LICENSE).
