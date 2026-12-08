select
    _dlt_valid_from    as valid_from,
    _dlt_valid_to      as valid_to,
    referenznummer     as job_id,

    -- the search field is added by the dlt source; rows loaded before job_field became a list
    -- have no value, and back then only 'Informatik' was searched
    coalesce(berufsfeld, 'Informatik') as job_field

from {{ source('raw', 'jobs')}}
