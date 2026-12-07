{{ config(tags=['clean_skills']) }}

select
    run_id,
    job_id,
    description_hash,
    raw_skill
from {{ source('extraction', 'raw_skills') }}
