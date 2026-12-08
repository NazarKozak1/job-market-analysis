select
    referenznummer                           as job_id,
    arbeitgeber_kundennummer_hash            as employer_id,              -- 360 NULL VALUES
    _dlt_load_id                             as dlt_load_id,
    _dlt_id                                  as dlt_id,

    trim(coalesce(stellenangebots_titel, 'unknown'))  as job_title,       -- 15 NULL VALUES
    trim(stellenangebots_beschreibung)                as job_description, -- no null and '' values
    hauptberuf                                        as occupation,      -- e.g. 'Fachinformatiker/in - Systemintegration'

    stellenangebotsart                                as employment_type,
    arbeitszeit_vollzeit   as is_full_day,

    verguetungsangabe as payment_type,                                    -- TODO  for next three columns value will be set to NULL if payment_type not in ('JAHRESGEHALT', 'STUNDENLOHN')
    gehaltsspanne_von as payment_min,
    gehaltsspanne_bis as payment_max,
    festgehalt        as fixed_payment,

    coalesce(ist_arbeitnehmer_ueberlassung, false) as is_work_agency,

    homeofficeprozent                              as remote_work_percentage,

    trim(coalesce(firma, 'unknown'))               as employer_name,

    coalesce(ist_behinderung_gefordert, false)     as is_for_disabled_applicants

from {{ source('raw', 'jobs_details_extended') }}