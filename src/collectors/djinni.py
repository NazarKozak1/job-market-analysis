# src/collectors/djinni.py
from typing import Optional
import requests
from pathlib import Path
from bs4 import BeautifulSoup
from typing import List, Dict, Any
from src.collectors.base import BaseCollector
import time
from src.models import JobItem
from fake_useragent import UserAgent


class DjinniCollector(BaseCollector):
    """Collector for djinni.co job listings."""
    source_name = "djinni"

    def __init__(
            self,
            key_words: str,
            data_dir: Path,
            use_cache: bool = False,
            raw_dir: Optional[Path] = None,
    ):

        safe_keywords = key_words.replace(" ", "_")
        cache_file = data_dir / f"djinni_{safe_keywords}.json"


        super().__init__(
            cached_file=cache_file,
            use_cache=use_cache,
            raw_dir=raw_dir
        )

        self.key_words = key_words

        # URL Setup
        base_url = "https://djinni.co"
        processed_keywords = key_words.lower().replace(" ", "%20")
        self.base_url = base_url
        self.processed_url = f"{self.base_url}/jobs/?all_keywords={processed_keywords}"

        self.headers = self._get_headers()


    def _get_headers(self) -> Dict[str, str]:
        """Generates HTTP headers with a random User-Agent to avoid bot detection."""
        try:
            ua = UserAgent()
            agent = ua.chrome
        except Exception as e:
            self.logger.warning(f"cannot generate UserAgent ({e}). Using default UserAgent")
            agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

        self.logger.info(f"Current User-Agent: {agent}")
        return {"User-Agent": agent}


    def _save_html_debug(self, html: str, page: int):
        if self.raw_dir:
            filename = f"djinni_page_{page}.html"
            path = self.raw_dir / filename
            try:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(html)
            except Exception as e:
                self.logger.warning(f"cannot save HTML: {e}")



    def _parse_job(self, job_block) -> Dict[str, Any]:
        """Extracts individual job details from an HTML block and returns a dictionary."""

        # company name
        company_block = job_block.select_one(
            "div.d-flex.flex-wrap.align-items-center.gap-1.fs-5.mb-2.text-secondary"
        )

        company_tag = company_block.select_one("a.js-analytics-event") if company_block else None
        company_name = company_tag.text.strip() if company_tag else None

        # job title
        title_tag = job_block.select_one("h2 a.job-item__title-link")
        job_title = title_tag.text.strip() if title_tag else None

        # full description
        description_block = job_block.select_one("span.js-original-text")

        if description_block:
            job_description = description_block.get_text(separator="\n", strip=True)
        else:
            job_description = None

        job_item = JobItem(
            job_title=job_title,
            job_description=job_description,
            company_name=company_name,
            source=self.source_name,
        )

        return job_item.to_dict()


    def _collect_internal(self, max_pages: Optional[int] = None) -> List[Dict[str, Any]]:
        """Iterates through paginated job search results and collects job data."""
        results = []
        page = 1

        current_url = self.processed_url
        while True:
            self.logger.debug(f"processing page {page}")

            resp = requests.get(current_url, headers=self.headers, timeout=10)
            resp.raise_for_status()

            soup = BeautifulSoup(resp.text, "html.parser")
            job_blocks = soup.select("ul.list-unstyled.list-jobs.mb-4 > li.mb-4")

            for job_block in job_blocks:
                job_data = self._parse_job(job_block)
                results.append(job_data)

            # find new page
            next_page_tag = soup.select_one(
                f"ul.pagination.pagination_with_numbers li.page-item a[href*='page={page + 1}']"
            )
            if next_page_tag:
                href = next_page_tag.get("href")
                current_url = self.base_url + href
            else:
                break

            if max_pages is not None and page >= max_pages:
                break


            self._save_html_debug(str(soup), page)
            page += 1
            time.sleep(10)

        return results



if __name__ == "__main__":
    from src.utils.logger import setup_logging
    setup_logging()

    dCol = DjinniCollector(
        key_words="Data Science",
        data_dir=Path("../../data/parsed_data/djinni"),
        #raw_dir=Path("../../data/raw_html/djinni"),
    )

    result = dCol.collect()

    print(len(result))


