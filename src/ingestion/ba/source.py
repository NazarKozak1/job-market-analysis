# src/ingestion/ba/source.py
from dlt.sources.helpers.rest_client import RESTClient
from dlt.sources.helpers.rest_client.paginators import PageNumberPaginator
import base64
from dlt.sources.helpers import requests
import logging
import dlt


logger = logging.getLogger(__name__)


@dlt.source(name="ba")
def ba(
        headers: dict = dlt.secrets.value,
        base_url: str = dlt.config.value,
        details_url: str = dlt.config.value,
        location: str = dlt.config.value,
        search_radius: int = dlt.config.value,
        job_field: list[str] = dlt.config.value,
        page_size: int = dlt.config.value,
        max_page: int = dlt.config.value,
):
    logger.info("Starting collecting data from Bundesagentur fuer Arbeit")



    # rest client for pagination
    client = RESTClient(
        base_url=base_url,
        headers=headers,
        data_selector="ergebnisliste",
        paginator=PageNumberPaginator(
            base_page=1,
            page_param="page",
            total_path=None,
            maximum_page=max_page,
        ),
    )

    @dlt.resource(
        name="jobs",
        primary_key="referenznummer",
        write_disposition={"disposition": "merge", "strategy": "scd2"} # type: ignore
    )
    def jobs():
        for field in job_field:
            logger.info(f"Searching jobs in Berufsfeld '{field}'")
            params = {
                "wo": location,
                "berufsfeld": field,
                "size": page_size,
                "umkreis": search_radius
            }
            for page in client.paginate("/jobs", params=params):
                for job in page:
                    job["berufsfeld"] = field  # the API doesn't return it; keep it to filter by field in dbt
                yield page

    @dlt.transformer(
        data_from=jobs, # type: ignore
        name="jobs_details_extended",
        primary_key='referenznummer',
        write_disposition="merge"
    )
    def jobs_details_extended(page):
        known = dlt.current.resource_state().setdefault("aenderungsdatum_by_ref", {})

        for job in page:
            ref = job.get("referenznummer") # str

            if ref is None:
                logger.warning(f"Job without referenznummer, skipping: {job.get('titel')}")
                continue

            changed_at = job.get("aenderungsdatum")
            if ref in known and known[ref] == changed_at:
                continue

            try:
                ref_base64 = base64.b64encode(ref.encode()).decode()
                r = requests.get(details_url.format(ref_base64), headers=headers, timeout=30)
                r.raise_for_status()
            except requests.RequestException as e:
                logger.warning(f"Couldn't get details for {ref}: {e}")
                continue

            details = r.json()
            details["referenznummer"] = ref

            if details.get("stellenangebotsBeschreibung"):
                known[ref] = changed_at
            else:
                logger.info(f"Empty description for {ref}, will retry next run")

            yield details

    return jobs, jobs_details_extended