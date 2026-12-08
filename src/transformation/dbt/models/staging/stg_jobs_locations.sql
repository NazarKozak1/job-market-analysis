select
    breite            as latitude,
    laenge            as longitude,

    adresse__ort      as town,
    adresse__region   as region,

    _dlt_parent_id as dlt_parent_id,


from {{source('raw', 'jobs_details_extended__stellenlokationen')}}