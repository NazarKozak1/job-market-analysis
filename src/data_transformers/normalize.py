# src/data_transformers/normalize.py
import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer, util
from collections import Counter
from typing import List, Dict, Union, Optional, cast
from pathlib import Path
from src.utils.io import load_json
import warnings

# suppressing harmless warnings
from transformers import logging as transformers_logging
transformers_logging.set_verbosity_error()
warnings.filterwarnings("ignore", category=UserWarning)


class SkillNormalizer:
    """Normalizes technical skills by clustering semantic synonyms using SBERT embeddings."""

    def __init__(self,
                 min_count: Optional[int] = None,
                 model_name: str = 'all-MiniLM-L6-v2',
                 threshold: float = 0.85):

        self.min_count = min_count
        self.threshold = threshold
        self.model = SentenceTransformer(model_name)

    def _preprocess(self, text: str) -> str:
        if not isinstance(text, str):
            return ""

        text = text.lower().strip()
        if not text.isascii():
            return ""

        return text

    def _filter_and_count(self, skills: List[str]) -> pd.DataFrame:
        """Cleans skills and counts occurrences to identify canonical names."""
        try:
            cleaned_skills = [
                self._preprocess(skill)
                for skill in skills
                if isinstance(skill, str)
            ]

            # deleting ""
            cleaned_skills = [s for s in cleaned_skills if s]

            if not cleaned_skills:
                return pd.DataFrame(columns=['skill_clean', 'count'])

            counter = Counter(cleaned_skills)

            if self.min_count is not None:
                counter = {k: v for k, v in counter.items() if v >= self.min_count}

            df = pd.DataFrame(list(counter.items()), columns=['skill_clean', 'count'])
            sorted_df = df.sort_values('count', ascending=False).reset_index(drop=True)

        except Exception as e:
            print(f"Error filtering data: {e}")
            return pd.DataFrame(columns=['skill_clean', 'count'])

        return sorted_df

    def _make_embeddings(self, cleaned_df: pd.DataFrame) -> pd.DataFrame:
        """Generates vector representations for skills with context injection."""

        if cleaned_df.empty or 'skill_clean' not in cleaned_df.columns:
            return pd.DataFrame(columns=['skill_clean', 'count', 'embeddings'])

        try:
            skills = cleaned_df['skill_clean'].tolist()

            # Context Injection
            skills_with_context = [f"technical skill: {s}" for s in skills]

            # Vectorization
            embeddings = self.model.encode(
                skills_with_context,
                batch_size=64,
                show_progress_bar=True,
                convert_to_numpy=True
            )

            df_with_embeddings = pd.DataFrame(cleaned_df)
            df_with_embeddings["embeddings"] = list(embeddings)

            return df_with_embeddings

        except Exception as e:
            print(f"Error embedding: {e}")
            return pd.DataFrame(columns=['skill_clean', 'count', 'embeddings'])


    def _greedy_clustering(self, df_with_embeddings: pd.DataFrame) -> Dict[str, str]:
        """Maps synonymous skills to the most frequent representative using cosine similarity."""
        if not isinstance(df_with_embeddings, pd.DataFrame) or df_with_embeddings.empty:
            return {}

        if 'embeddings' not in df_with_embeddings.columns:
            return {}

        try:
            embeddings_matrix = np.stack(df_with_embeddings['embeddings'].values)
            cosine_scores = util.cos_sim(embeddings_matrix, embeddings_matrix)

            if not isinstance(cosine_scores, np.ndarray):
                cosine_scores = cosine_scores.cpu().numpy()

        except Exception as e:
            print(f"Error during making similarity matrix: {e}")
            return {}

        skill_mapping = {}
        processed_indices = set()

        for idx, row in df_with_embeddings.iterrows():
            if idx in processed_indices:
                continue

            current_skill = row['skill_clean']

            try:
                # Get similarity scores for current skill
                scores = cosine_scores[idx]

                # Find indices where similarity > threshold
                similar_indices = np.where(scores > self.threshold)[0]

                for sim_idx in similar_indices:
                    if sim_idx == idx or sim_idx in processed_indices:
                        continue

                    synonym = df_with_embeddings.iloc[sim_idx]['skill_clean']

                    # Map the synonym to the current (canonical/most frequent) skill
                    skill_mapping[synonym] = current_skill
                    processed_indices.add(sim_idx)

                # Mark current skill as processed so it's not mapped to something else later
                processed_indices.add(idx)

            except Exception as e:
                print(f"Error during finding synonyms: {e}")

        return skill_mapping

    def normalize(self, skills: Union[List[str], np.ndarray]) -> Dict[str, str]:
        skills_list = list(skills) if isinstance(skills, np.ndarray) else skills
        data_cleaned = self._filter_and_count(skills_list)
        data_with_embeddings = self._make_embeddings(data_cleaned)
        mapping_dict = self._greedy_clustering(data_with_embeddings)

        return mapping_dict


if __name__ == "__main__":
    try:
        data = load_json(
            Path(r"C:\Users\nazar\Desktop\pet projects\job-market-analysis\data\results\Data_Scientist.json"))
        df = pd.DataFrame(data)

        if "skills" in df.columns:
            df_exploded = df.explode("skills")
            skills = df_exploded["skills"].dropna().to_numpy().astype(str)
            skill_normalizer = SkillNormalizer(min_count=2)
            result = skill_normalizer.normalize(skills)

            for k, v in list(result.items())[:10]:
                print(f"{k} -> {v}")
    except Exception as e:
        print(f"Main execution error: {e}")