with last_load as (
    select max(inserted_at) as loaded_at
    from {{ source('raw', '_dlt_loads') }}
    where status = 0
)

select
    d.job_id,
    d.employer_id,
    d.dlt_load_id,
    d.dlt_id,

    j.job_field,
    d.occupation,

    d.job_title,
    d.job_description,

    d.employment_type,
    d.is_full_day,

    case
        when payment_type = 'JAHRESGEHALT' then d.payment_min
        when payment_type = 'STUNDENLOHN'  then d.payment_min * 40.0 * 52
        else NULL
    end as payment_min,

    case
        when payment_type = 'JAHRESGEHALT' then d.payment_max
        when payment_type = 'STUNDENLOHN'  then d.payment_max * 40.0 * 52
        else NULL
    end as payment_max,

    case
        when payment_type = 'JAHRESGEHALT' then d.fixed_payment
        when payment_type = 'STUNDENLOHN'  then d.fixed_payment * 40.0 * 52
        else NULL
    end as fixed_payment,

    d.is_work_agency,
    d.remote_work_percentage,
    d.employer_name,
    d.is_for_disabled_applicants,

    j.valid_from,
    j.valid_to
from {{ ref('stg_jobs_details') }} d join lateral(
        select *
        from {{ ref('stg_jobs') }} temp
        where temp.job_id = d.job_id
            and (
                temp.valid_to is NULL
                    or
                temp.valid_to >= (select loaded_at from last_load) - interval 30 day
                )
        order by temp.valid_from desc
        limit 1
    ) j
    on j.job_id = d.job_id
        and d.employment_type = 'ARBEIT'
        and d.is_full_day     = TRUE