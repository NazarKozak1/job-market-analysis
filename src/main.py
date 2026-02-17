# src/main.py
from pathlib import Path
import os
import logging
from src.utils.logger import setup_logging
from collectors import DjinniCollector, RemoteokCollector, JoobleCollector
from  data_transformers import JobPreprocessor, JobFeatureExtractor
from copy import deepcopy
from src.utils.io import save_json
from tqdm import tqdm
from typing import List, Dict, Any


ROOT_DIR = Path(__file__).parent.parent.resolve()
PARSED_DATA_DIR = ROOT_DIR / "data" / "parsed_data"
RESULTS_DIR = ROOT_DIR / "data" / "results"
LOG_PATH = ROOT_DIR / "logs" / "extracter_debug.log"
SEARCH_QUERY = "Data Scientist"

def collect_data(collectors_config) -> List[Dict[str, Any]]:
    final_parsed_result = []
    for CollectorClass, extra_kwargs in collectors_config:
        collector_data_dir = PARSED_DATA_DIR / CollectorClass.source_name
        os.makedirs(collector_data_dir, exist_ok=True)

        try:
            collector = CollectorClass(
                key_words=SEARCH_QUERY,
                data_dir=collector_data_dir,
                **extra_kwargs
            )

            search_result = collector.collect()
            final_parsed_result.extend(search_result)

        except Exception as e:
            logging.error(e)

    return final_parsed_result

def clean_data(final_parsed_result) -> List[Dict[str, Any]]:
    job_preprocessor = JobPreprocessor(final_parsed_result)
    cleaned_data = job_preprocessor.preprocess()
    return cleaned_data


def extract_features(cleaned_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    data_with_extracted_features = deepcopy(cleaned_data)
    skill_extractor = JobFeatureExtractor(model_name="mistral-nemo") # Model selection depends on available VRAM
    for job_clean in tqdm(data_with_extracted_features,  desc="Extracting features", unit="job"):
        try:
            job_description = job_clean.get("job_description", "")
            job_title = job_clean.get("job_title", "")

            extracted_result = skill_extractor.extract(
                title=job_title,
                description=job_description
            )

            job_clean["skills"] = extracted_result.get("skills", [])
            job_clean["seniority"] = extracted_result.get("seniority", "")
            job_clean["min_years"] = extracted_result.get("min_years", -1)
        except Exception as e:
            logging.error("Error extracting features: ", e)

    return data_with_extracted_features


def main():
    PARSED_DATA_DIR.mkdir(exist_ok=True)
    collectors_config = [
        (DjinniCollector, {'use_cache':True}),
        (RemoteokCollector,{'use_cache':True}),
        (JoobleCollector, {"max_iter": 55, 'use_cache':True}),
    ]

    # collecting data
    final_parsed_result = collect_data(collectors_config)

    # cleaning data
    cleaned_data = clean_data(final_parsed_result)

    # extracting features
    data_with_extracted_features = extract_features(cleaned_data)

    # saving extracted features
    RESULTS_DIR.mkdir(exist_ok=True)
    filename = SEARCH_QUERY.replace(" ", "_") + ".json"

    try:
        save_json(data_with_extracted_features, RESULTS_DIR / filename)
    except Exception as e:
        logging.error("Error saving results: ", e)




if __name__ == "__main__":
    setup_logging(log_file=LOG_PATH)
    main()