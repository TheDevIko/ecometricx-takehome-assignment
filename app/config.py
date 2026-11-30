import os
from pathlib import Path

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://meter:meter@localhost:5432/meter")
UTILITY_API_BASE_URL = os.getenv("UTILITY_API_BASE_URL", "http://localhost:8080")

LLM_API_KEY = os.getenv("LLM_API_KEY")
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1")
REPORT_MODEL = os.getenv("REPORT_MODEL" ,"openai/gpt-oss-20b")   # check Groq's current model list
REPORTS_DIR = Path(os.getenv("REPORTS_DIR", "reports"))