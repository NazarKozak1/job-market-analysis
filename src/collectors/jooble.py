# src/collectors/jooble.py
import requests
from typing import List, Dict, Any, Optional
from src.collectors.base import BaseCollector
from src.models import JobItem
from dotenv import load_dotenv
import os
from pathlib import Path
import time
import random
import json


class JoobleCollector(BaseCollector):
    """Collector for Jooble using API for listings and DrissionPage for deep scraping."""

    source_name = "jooble"

    def __init__(
        self,
        key_words: str,
        data_dir: Path,
        use_cache: bool = False,
        raw_dir: Optional[Path] = None,
        max_iter: Optional[int] = None
    ):

        safe_keywords = key_words.replace(" ", "_")
        cache_file = data_dir / f"jooble_{safe_keywords}.json"

        super().__init__(
            cached_file=cache_file,
            use_cache=use_cache,
            raw_dir=raw_dir
        )

        self.key_words = key_words
        self.max_iter = max_iter
        self.api_url = 'https://ua.jooble.org/api/{}'
        self._page = None

    def _save_raw_response(self, data: dict[str, Any] | list[Any]):
        if self.raw_dir:
            file_path = self.raw_dir / f"jooble_raw.json"

            try:
                file_path.write_text(
                    json.dumps(data, ensure_ascii=False, indent=2),
                    encoding="utf-8"
                )
                self.logger.debug(f"Saved {len(data)} items to {file_path}")
            except Exception as e:
                self.logger.error(f"Failed to save JSON to {file_path}: {e}")

    def _get_browser_page(self):
        """Initializes a Chromium instance lazily if it doesn't exist."""
        if self._page is None:
            from DrissionPage import ChromiumPage
            self.logger.info("Opening Chromium browser instance...")
            self._page = ChromiumPage()
        return self._page

    def _prepare_job_dict(self, job_raw: Dict[str, Any]) -> Dict[str, Any]:
        """Navigates to the job link to extract the full description text."""
        job_title = job_raw.get("title")
        job_link = job_raw.get("link")
        company_name = job_raw.get("company")
        source = job_raw.get("source", self.source_name)

        try:
            page = self._get_browser_page()

            try:
                page.get(job_link)
            except Exception as e:
                self.logger.exception(f"Failed to get parse link: {job_link}. Error: {e}")
                page.stop_loading()

            el = page.ele('css:div[data-test-name="_jobDescriptionBlock"]', timeout=15)

            full_description = None
            if el:
                full_description = el.text.strip()
            else:
                el_side = page.ele('.W_m8_G', timeout=2)
                if el_side:
                    full_description = el_side.text.strip()

            if not full_description:
                self.logger.warning(f"Empty description for: {job_link}")


            time.sleep(random.uniform(1, 3))

        except Exception as e:
            self.logger.error(f"Failed to parse job description: {job_link} | Error: {e}")
            full_description = None

        job_item = JobItem(
            job_title=job_title,
            job_description=full_description,
            company_name=company_name,
            source=source,
        )

        return job_item.to_dict()


    def _collect_internal(self) -> List[Dict[str, Any]]:
        """Orchestrates API requests and iterates through paginated job results."""
        try:
            load_dotenv()
            api_key = os.getenv("JOBLE_API_KEY")
            final_url = self.api_url.format(api_key)
        except Exception as e:
            self.logger.exception(f"Error reading api KEY from .env: {e}")
            return []

        page = 1
        final_result = []
        while True:
            payload = {
                "keywords": self.key_words,
                "page": page,
            }

            try:
                response = requests.post(final_url, json=payload)

                if response.status_code != 200:
                    self.logger.exception(f"Failed to get data from {self.api_url}")
                    break

                data = response.json()

                if page == 1:
                    total_count = data.get("totalCount", None)
                    if total_count:
                        self.logger.info(f"Found approx {total_count} jobs")

                #self._save_raw_response(data)

                jobs_on_page = data.get("jobs", [])

                if not jobs_on_page:
                    self.logger.debug(f"Parsing complete, no more jobs on page")
                    break
                else:
                    for job in jobs_on_page:
                        final_result.append(self._prepare_job_dict(job))
                        #self.logger.debug(f"Parsing complete, job")
                    self.logger.debug(f"Page {page} loaded. (+{len(jobs_on_page)} jobs). Total: {len(final_result)}")


                if self.max_iter is not None and page >= self.max_iter:
                    self.logger.debug("Max iteration reached")
                    break

                page += 1
                time.sleep(1)  # so API won't block requests

            except Exception as e:
                self.logger.exception(e)
                break


        return final_result


if __name__ == "__main__":
    from src.utils.logger import setup_logging
    setup_logging()

    jCol = JoobleCollector(
        key_words="Data Scientist",
        data_dir=Path("../../data/parsed_data/jooble"),
        raw_dir=Path("../../data/raw_json/jooble/"),
        max_iter=1,
    )

    result = jCol.collect()