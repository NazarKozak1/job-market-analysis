{{ config(tags=['clean_skills']) }}

-- One row per (job, canonical skill), only for:
--   * the extraction run skill_map was built from (latest completed run);
--   * the CURRENT version of each job (description hash matches marts_jobs).
with source_run as (
    select distinct run_id from {{ ref('stg_skill_map') }}
),

current_jobs as (
    select job_id, md5(job_description) as description_hash
    from {{ ref('marts_jobs') }}
)

select distinct
    s.job_id,
    m.canonical_skill
from {{ ref('stg_raw_skills') }} as s
join source_run as r
  on r.run_id = s.run_id
join current_jobs as j
  on j.job_id = s.job_id
 and j.description_hash = s.description_hash
join {{ ref('stg_skill_map') }} as m
  on m.raw_skill = s.raw_skill
