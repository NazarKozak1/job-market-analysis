{{ config(tags=['clean_skills']) }}

-- One row per canonical skill: how many current jobs ask for it and what they pay.
with total as (
    select count(*) as job_total from {{ ref('marts_jobs') }}
)

select
    s.canonical_skill                                         as skill,
    count(*)                                                  as job_count,
    round(count(*) / any_value(t.job_total), 4)               as job_share,       -- of all jobs in marts_jobs
    count(j.payment_year)                                     as jobs_with_payment,
    median(j.payment_year)                                    as median_payment_year
from {{ ref('int_job_skills') }} as s
join {{ ref('marts_jobs') }} as j
  on j.job_id = s.job_id
cross join total as t
group by s.canonical_skill
order by job_count desc, skill
