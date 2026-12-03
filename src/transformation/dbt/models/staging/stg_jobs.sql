select
    _dlt_valid_from    as valid_from,
    _dlt_valid_to      as valid_to,
    referenznummer     as job_id

from {{ source('raw', 'jobs')}}