# src/data_transformers/extract.py
import ollama
import json
import re
import logging
from typing import Dict, Any

# mistral-nemo
# qwen2.5:7b
# gemma2:9b

class JobFeatureExtractor:
    """Uses Local LLM (via Ollama) to extract structured features from job descriptions."""

    def __init__(self, model_name: str = "qwen2.5:7b"):
        self.logger = logging.getLogger(self.__class__.__name__)
        self.model_name = model_name

        try:
            ollama.list()
            self.logger.info(f"Connected to Ollama. Using model: {self.model_name}")
        except Exception as e:
            self.logger.error(f"Could not connect to Ollama: {e}")

    def _clean_return_string(self, json_str: str) -> str:
        """Removes markdown tags and extracts a clean JSON string using regex."""
        json_str = re.sub(r'```(?:json)?', '', json_str)


        match = re.search(r'(\{.*})', json_str, re.DOTALL)
        if match:
            return match.group(1)
        return json_str

    def extract(self, title: str, description: str) -> Dict[str, Any]:
        """Sends job data to LLM and returns validated seniority, years of experience, and skills."""
        if not description:
            return {"seniority": "Unknown", "min_years": 0, "skills": []}

        system_prompt = """
        You are an expert IT Recruiter. Analyze the Job Title and Description.
        Extract the following information in strict JSON format.

        ### 1. SENIORITY
        One of ["Intern", "Junior", "Middle", "Senior", "Lead", "Principal", "Architect", "Unknown"].
        
        CRITICAL RULES:
        - LOOK ONLY AT THE JOB TITLE.
        - IF the title is generic (e.g., "Data Scientist", "Python Developer", "Software Engineer") -> RETURN "Unknown".
        - DO NOT infer seniority from years of experience in the description.
        
        ANTI-HALLUCINATION EXAMPLES:
        - Title: "Data Scientist", Desc: "5 years experience" -> Result: "Unknown"
        - Title: "Senior Python Dev", Desc: "2 years experience" -> Result: "Senior"
        - Title: "Java Developer", Desc: "Team Lead responsibilities" -> Result: "Unknown"

        ### 2. "min_years": Integer.
       - LOOK FOR PATTERNS like: "X+ years", "at least X years", "X-Y years".
       - FOCUS on sections: "Requirements", "What You Need", "Experience".
       - Extract the explicit number. If "3-5 years", return 3.
       - Return -1 ONLY if absolutely no number is found.

        ### 3. SKILLS
        List of technical HARD SKILLS (Tools, Languages, Frameworks).
        
        RULES:
        - ATOMICITY: Split combined items. 
          * Bad: "Prompt Engineering (OpenAI / Claude)" 
          * Good: ["Prompt Engineering", "OpenAI", "Claude"]
        - EXCLUDE TASKS: Ignore verbs/activities like "Refactoring", "Documenting", "Testing", "Mentoring", "Unit Testing".
        - EXCLUDE SOFT SKILLS: Ignore "Communication", "Leadership", "English".
        - NORMALIZE: "NLP (Natural Language Processing)" -> "NLP".

        Output structure example:
        {
            "seniority": "Unknown",
            "min_years": 4,
            "skills": ["Python", "FastAPI", "MySQL", "MongoDB", "NLP", "OpenAI", "Claude"]
        }
        
        Return ONLY valid JSON.
        """

        response_content = ""
        try:
            response = ollama.chat(
                model=self.model_name,
                messages=[
                    {'role': 'system', 'content': system_prompt},
                    {'role': 'user', 'content': f"JOB TITLE: {title}\n\nJOB DESCRIPTION:\n{description}"}
                ],
                options={
                    'temperature': 0.0,
                    'num_ctx': 4096
                }
            )

            response_content = response['message']['content']
            clean_json = self._clean_return_string(response_content)
            data = json.loads(clean_json)

            # result validation
            return {
                "seniority": data.get("seniority", "Unknown"),
                "min_years": data.get("min_years", -1),
                "skills": list(set(data.get("skills", [])))
            }

        except json.JSONDecodeError:
            self.logger.error(f"Failed to decode JSON. Raw response: {response_content}...")
            return {"seniority": "Unknown", "min_years": 0, "skills": []}
        except Exception as e:
            self.logger.error(f"Error during extraction: {e}")
            return {"seniority": "Unknown", "min_years": 0, "skills": []}




if __name__ == "__main__":
    from src.utils.logger import setup_logging
    setup_logging()

    extractor = JobFeatureExtractor()

    sample_text = "20 січня 2026\nData Scientist (FinTech, AI, Payment Routing)\nза кордоном, віддалено\nData Scientist (FinTech, AI, Payment Routing)— тільки для тих, хто хоче змінювати правила гри\n📍 Локація : Лондон / Лісабон / Київ (гібрид/віддалено)\n🕒 Формат : Повна зайнятість\n📈 Рівень : Middle / Senior\nКого ми шукаємо?\nТи втомився від нудних ML-завдань і хочеш створювати AI, який реально керує платежами?\nМи шукаємо креативного Data Scientist , який не просто аналізує дані, а будує інтелект, здатний у реальному часі приймати рішення про маршрутизацію платежів.\nЩо ми будуємо?\n— AI-движок динамічного роутингу , який аналізує тисячі транзакцій щосекунди.\n— Автоматичну систему управління decline-платежами — AI сам вирішує, куди направити повторний платіж.\n— Інтелектуальну аналітику , яка розуміє реальну платоспроможність клієнта.\n— Нейромережу , яка самостійно навчається на живих транзакціях і підвищує конверсію.\nСистема вже на стадії MVP, і твоя задача — довести її до рівня, коли AI керує платежами краще за людину.\nЩо тобі доведеться робити?\n✅ Проектувати ML-моделі, що у реальному часі обирають платіжні маршрути з максимальною ймовірністю успіху.\n✅ Оптимізувати declines, знаходити закономірності відмов і підвищувати конверсію.\n✅ Інтегрувати AI з FinTech-інфраструктурою (PSP, еквайєри, банки, крипто-шлюзи).\n✅ Автоматизувати аналітику, щоб рішення приймалися на льоту , а не «заднім числом».\n✅ Аналізувати платіжні дані: карти, wallets, банки, крипта — оптимізувати все, що можна .\nКого ми чекаємо?\nТи не просто Data Scientist. Ти розумієш, як AI перетворює дані на value .\n🔹 Глибокий ML-досвід — не просто знаєш Python (або інші мови), а реально впроваджував моделі в продакшн.\n🔹 Python + Pandas, NumPy, Scikit-Learn, TensorFlow, PyTorch.\n🔹 SQL і Big Data — вмієш працювати з хаосом і знаходити інсайти.\n🔹 Kafka, Spark Streaming — тут усе в реальному часі .\n🔹 API-інтеграції — ти знаєш, як поєднати AI з платіжними шлюзами та банками.\n🔹 ETL, Data Engineering — вмієш нормалізувати й готувати дані.\nБуде плюсом:\n➕ Досвід у FinTech, платежах, high-risk .\n➕ Fraud Detection, A/B-тестування, сегментація клієнтів .\n➕ Деплой ML-моделей в AWS/GCP/Azure .\n➕ Сильна математика — статистика, лінійна алгебра, теорія ймовірностей .\nЯк це буде працювати?\n🚀 Фаза 1: Розбираєшся в платежах і AI-стратегії → MVP-модель, яка вже приносить користь.\n🚀 Фаза 2: AI сам вирішує, куди відправляти платежі → Оптимізація даних і declines.\n🚀 Фаза 3: AI керує платежами без людини → Автоматизація аналітики, зростання конверсії.\nЩо ти отримаєш?\n💰 Зарплата + бонуси — твій AI створює цінність, і це цінується.\n⚡ Вплив — твої рішення визначають, як світ буде платити.\n🌍 Глобальний FinTech — офіси в Лондоні, Лісабоні, Києві, ліцензії на Мальті та у Великобританії.\n🛠️ Свобода — офіс або віддалено, головне результат .\n🚀 Робота з топовими PSP та еквайєрами , доступ до cutting-edge технологій.\n👥 Власна команда — ти не просто створюєш AI, а збираєш свою команду для його масштабування.\n📈 Опціони — твоя робота має бути не просто зарплатою, а інвестицією в майбутнє .\nЯк податися?\n📩 Надсилай резюме та ML-кейси\nЯкщо ти не боїшся складних задач , хочеш створювати AI, що реально керує платежами, і впливати на індустрію — це твій шанс . 🚀"
    sample_title = "Data Scientist (FinTech, AI, Payment Routing)"

    skills = extractor.extract(title=sample_title, description=sample_text)
    print(f"Extracted Skills: {skills}")
