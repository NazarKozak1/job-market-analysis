{{ config(tags=['clean_skills']) }}

select
    raw_skill,
    canonical_skill,
    run_id      -- extraction run the map was built from (latest completed one)
from {{ source('normalisation', 'skill_map') }}
