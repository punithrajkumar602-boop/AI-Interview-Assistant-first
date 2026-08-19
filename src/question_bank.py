"""
Generates interview questions for a given role and difficulty level
using the LLM. Falls back to a small static question bank if the
LLM call fails, so the app never breaks mid-session.
"""
import random
from langchain_groq import ChatGroq
from langchain.prompts import ChatPromptTemplate

from src.config import GROQ_API_KEY, LLM_MODEL

FALLBACK_QUESTIONS = {
    "easy": [
        "What is the difference between a list and a tuple in Python?",
        "What is overfitting in machine learning?",
        "What does the acronym RAG stand for in the context of LLMs?",
    ],
    "medium": [
        "Explain how a transformer's self-attention mechanism works.",
        "What is the difference between fine-tuning and RAG for domain adaptation?",
        "How would you handle class imbalance in a classification problem?",
    ],
    "hard": [
        "Design a system to detect hallucinations in a production RAG pipeline.",
        "How would you reduce latency in an LLM-based agent system with multiple tool calls?",
        "Explain the tradeoffs between LoRA and full fine-tuning for a 7B parameter model.",
    ],
}

QUESTION_PROMPT = ChatPromptTemplate.from_template("""
You are a technical interviewer for a {role} position.
Generate ONE interview question at {difficulty} difficulty.
The question should be practical and commonly asked in real interviews.
Do not include the answer. Return ONLY the question text, nothing else.

Previously asked questions in this session (avoid repeating topics):
{asked_questions}
""")


def _get_llm():
    return ChatGroq(groq_api_key=GROQ_API_KEY, model_name=LLM_MODEL, temperature=0.7)


def generate_question(role: str, difficulty: str, asked_questions: list) -> str:
    """Generates a new interview question, using the LLM with a static fallback."""
    try:
        llm = _get_llm()
        chain = QUESTION_PROMPT | llm
        result = chain.invoke({
            "role": role,
            "difficulty": difficulty,
            "asked_questions": "\n".join(asked_questions) if asked_questions else "None yet",
        })
        question = result.content.strip()
        if question:
            return question
        raise ValueError("Empty question returned")
    except Exception as e:
        print(f"[INFO] LLM question generation failed ({e}); using fallback question bank.")
        pool = [q for q in FALLBACK_QUESTIONS.get(difficulty, FALLBACK_QUESTIONS["easy"])
                if q not in asked_questions]
        if not pool:
            pool = FALLBACK_QUESTIONS.get(difficulty, FALLBACK_QUESTIONS["easy"])
        return random.choice(pool)
