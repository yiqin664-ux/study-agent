import os
from dotenv import load_dotenv

load_dotenv()

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
DEEPSEEK_BASE_URL = "https://api.deepseek.com"
MODEL_NAME = "deepseek-chat"

REFLECT_THRESHOLD = 0.6
QUESTIONS_PER_DAY = 3
MAX_RETRIES = 2

DB_PATH = "agent_state.db"
SEED_PATH = "seed_questions.json"