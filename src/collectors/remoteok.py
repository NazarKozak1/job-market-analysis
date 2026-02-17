# src/collectors/remoteok.py
from src.collectors.base import BaseCollector
from typing import Optional
from pathlib import Path
from typing import List, Dict, Any
from bs4 import BeautifulSoup
import json
from src.models import JobItem

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager


class RemoteokCollector(BaseCollector):
    """Collector for RemoteOK.com using Selenium for JS rendering."""
    source_name = "remoteok"

    def __init__(
            self,
            key_words: str,
            data_dir: Path,
            use_cache: bool = False,
            raw_dir: Optional[Path] = None,
            save_raw_html: bool = False
    ):

        safe_keywords = key_words.replace(" ", "_")
        cache_file = data_dir / f"remoteok_{safe_keywords}.json"

        super().__init__(
            cached_file=cache_file,
            use_cache=use_cache,
            raw_dir=raw_dir
        )

        self.key_words = key_words
        self.save_raw_html = save_raw_html

        base_url = "https://remoteok.com/"
        processed_keywords = key_words.lower().replace(" ", "%20")
        self.url = f"{base_url}?search={processed_keywords}"


    def _save_html_debug(self, html: str):
        if self.raw_dir:
            self.raw_dir.mkdir(parents=True, exist_ok=True)
            path = self.raw_dir / "remoteok_last_session.html"
            try:
                path.write_text(html, encoding="utf-8")
                self.logger.debug(f"HTML debug saved to {path}")
            except Exception as e:
                self.logger.warning(f"Failed to save HTML debug: {e}")


    def _get_headless_driver(self) -> webdriver.Chrome:
        """Configures and returns a headless Chrome driver with anti-detection flags."""
        options = Options()

        options.add_argument("--headless=new")
        options.add_argument("--disable-gpu")
        options.add_argument("--window-size=1920,1080")

        options.add_argument(
            "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
        options.add_argument("--disable-blink-features=AutomationControlled")

        driver = webdriver.Chrome(
            service=Service(ChromeDriverManager().install()),
            options=options
        )
        return driver



    def _parse_job(self, job_block) -> Dict[str, Any]:
        """Extracts job details from HTML, prioritizing structured JSON-LD data."""

        # title
        title_element = job_block.select_one('h2[itemprop="title"]')

        job_title = None
        if title_element:
            job_title = title_element.get_text(strip=True)

        # full description(is in application/ld+json)
        script_tag = job_block.find("script", type="application/ld+json")

        try:
            data = json.loads(script_tag.string)
            job_description = data.get("description")
        except (json.JSONDecodeError, TypeError):
            job_description = None


        # company name
        company_name_element = job_block.select_one('h3[itemprop="name"]')

        company_name = None
        if company_name_element:
            company_name = company_name_element.get_text(strip=True)

        job_item = JobItem(
            job_title=job_title,
            job_description=job_description,
            company_name=company_name,
            source=self.source_name,
        )

        return job_item.to_dict()



    def _collect_internal(self) -> List[Dict[str, Any]]:
        """Handles browser lifecycle and scrapes job listings from the search page."""

        results = []
        driver = self._get_headless_driver()

        try:
            self.logger.info(f"Loading page (in background) {self.url}")
            driver.get(self.url)

            from selenium.webdriver.support.ui import WebDriverWait
            from selenium.webdriver.support import expected_conditions as ec
            from selenium.webdriver.common.by import By

            wait = WebDriverWait(driver, 15)
            wait.until(ec.presence_of_element_located((By.CSS_SELECTOR, "tr.job:not(.placeholder)")))

            html = driver.page_source
            soup = BeautifulSoup(html, "html.parser")

            self._save_html_debug(str(soup))
            job_rows = soup.select("tr.job:not(.placeholder)")

            self.logger.info(f"found {len(job_rows)} jobs")
            for row in job_rows:
                results.append(self._parse_job(row))


        except Exception as e:
            self.logger.exception(f"Error parsing data: {str(e)}")
        finally:
            driver.quit()

        return results


if __name__ == "__main__":
    from src.utils.logger import setup_logging
    setup_logging()

    rCol = RemoteokCollector(
        key_words="Data Scientist",
        data_dir=Path("../../data/parsed_data/remoteok"),
        raw_dir=Path("../../data/raw_html/remoteok"),
    )

    result = rCol.collect()





