select
    job_id,
    employer_id,
    dlt_load_id,
    dlt_id,

    job_field,
    occupation,

    job_title,
    job_description,

    employment_type,
    is_full_day,

    coalesce(
        fixed_payment,
        (payment_min + payment_max) / 2.0,
        payment_min,
        payment_max
    ) as payment_year,

    is_work_agency,
    remote_work_percentage,
    employer_name,
    is_for_disabled_applicants,

    valid_from,
    valid_to
from {{ ref('int_jobs') }}
where job_description is not null and job_description <> ''