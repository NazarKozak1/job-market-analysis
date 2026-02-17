# src/data_transformers/preprocess.py
import re
import logging
from typing import List, Dict, Any
import copy
from difflib import SequenceMatcher
from tqdm import tqdm


class JobPreprocessor:
    """Handles text cleaning and fuzzy deduplication of job descriptions."""

    def __init__(self,
                 data: List[Dict[str, Any]],
                 similarity_threshold: float = 0.9,):

        self.logger = logging.getLogger(self.__class__.__name__)
        self.similarity_threshold = similarity_threshold

        if isinstance(data, list):
            self.data = copy.deepcopy(data)
        else:
            raise ValueError("Data must be a list of dicts")

    def _clean_text(self, text: str) -> str:
        """Removes HTML artifacts, normalizes whitespaces, and trims empty lines."""
        if not isinstance(text, str):
            return ""

        text = text.replace('\xa0', ' ').replace('\t', ' ')
        text = re.sub(r' +', ' ', text)
        text = re.sub(r'\n\s*\n+', '\n', text)

        lines = [line.strip() for line in text.split('\n')]
        text = '\n'.join([line for line in lines if line])  # delete blank lines

        return text.strip()

    def _preprocess_text(self) -> None:
        initial_count = len(self.data)
        cleaned_data = []

        for job in self.data:
            desc = job.get('job_description')

            clean_desc = self._clean_text(desc)
            if clean_desc:
                job['job_description'] = clean_desc
                cleaned_data.append(job)

        self.data = cleaned_data
        removed = initial_count - len(self.data)
        if removed > 0:
            self.logger.info(f"Removed {removed} items with empty descriptions.")


    def _calculate_similarity(self, a: str, b: str) -> float:
        return SequenceMatcher(None, a, b).ratio()


    def _delete_duplicates(self) -> None:
        """Identifies and removes similar job postings using SequenceMatcher with length optimization."""
        unique_jobs = []
        duplicates_count = 0

        for current_job in tqdm(self.data, desc="Deduplicating", unit="job"):
            current_desc = current_job.get('job_description', '')
            current_desc_len = len(current_desc)

            is_duplicate = False

            for seen_job in unique_jobs:
                seen_desc = seen_job.get('job_description', '')
                seen_desc_len = len(seen_desc)

                if current_desc_len == 0 or seen_desc_len == 0:
                    continue

                # optimisation
                len_diff_ratio = abs(current_desc_len - seen_desc_len) / max(current_desc_len, seen_desc_len)

                if len_diff_ratio > (1 - self.similarity_threshold + 0.04):
                    continue

                # calculating similarity
                similarity = self._calculate_similarity(current_desc, seen_desc)

                if similarity >= self.similarity_threshold:
                    is_duplicate = True
                    break

            if not is_duplicate:
                unique_jobs.append(current_job)
                #self.logger.debug(f"unique job: {current_job}")
            else:
                duplicates_count += 1
                #self.logger.debug(f"duplicate job: {current_job}")

        self.logger.info(f"Removed {duplicates_count} duplicates (similarity >= {self.similarity_threshold})")
        self.data = unique_jobs


    def preprocess(self) -> List[Dict[str, Any]]:
        """Main pipeline: cleans text first, then performs deduplication."""
        self.logger.info("Starting to preprocessing data")
        self._preprocess_text()
        self._delete_duplicates()

        return copy.deepcopy(self.data)



if __name__ == "__main__":
    pass
