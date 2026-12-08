select
    j.job_id,

    l.latitude,
    l.longitude,

    l.town
from {{ ref('int_jobs') }} j join {{ ref('stg_jobs_locations') }} l
    on j.dlt_id = l.dlt_parent_id
        and l.latitude is not null
        and l.longitude is not null
        and l.region = 'BAYERN'