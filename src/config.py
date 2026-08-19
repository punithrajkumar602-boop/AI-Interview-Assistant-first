"""
Central configuration for the AI Interview Assistant.
"""
import os
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
LLM_MODEL = "llama-3.1-8b-instant"

# Difficulty levels, in order
DIFFICULTY_LEVELS = ["easy", "medium", "hard"]

# Score threshold (out of 10) above which difficulty increases
SCORE_UP_THRESHOLD = 7
# Score threshold below which difficulty decreases
SCORE_DOWN_THRESHOLD = 4

# Number of questions per mock interview session
QUESTIONS_PER_SESSION = 5

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "interview_sessions.db")

if not GROQ_API_KEY:
    print("[WARNING] GROQ_API_KEY not set. Add it to your .env file before running.")
