"""
Evaluates the user's spoken/typed answer to an interview question:
scores it 1-10, gives constructive feedback, and determines whether
the next question should get harder or easier.
"""
import re
import json
from langchain_groq import ChatGroq
from langchain.prompts import ChatPromptTemplate

from src.config import GROQ_API_KEY, LLM_MODEL, SCORE_UP_THRESHOLD, SCORE_DOWN_THRESHOLD, DIFFICULTY_LEVELS

EVAL_PROMPT = ChatPromptTemplate.from_template("""
You are a strict but fair technical interviewer evaluating a candidate's answer.

Question: {question}
Candidate's Answer: {answer}

Score the answer from 1 to 10 based on technical correctness, completeness, and clarity.
Then give 1-2 sentences of constructive feedback.

Respond ONLY in this exact JSON format, nothing else:
{{"score": <integer 1-10>, "feedback": "<your feedback>"}}
""")


def _get_llm():
    return ChatGroq(groq_api_key=GROQ_API_KEY, model_name=LLM_MODEL, temperature=0)


def _extract_json(text: str) -> dict:
    """Extracts the first JSON object found in the LLM's response text."""
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        return json.loads(match.group())
    raise ValueError("No JSON object found in LLM response")


def evaluate_answer(question: str, answer: str) -> dict:
    """
    Scores an answer 1-10 with feedback. Falls back to a neutral
    score if the LLM call or JSON parsing fails, so a session never crashes.
    """
    try:
        llm = _get_llm()
        chain = EVAL_PROMPT | llm
        result = chain.invoke({"question": question, "answer": answer})
        parsed = _extract_json(result.content)
        score = int(parsed["score"])
        feedback = parsed["feedback"]
    except Exception as e:
        print(f"[INFO] LLM evaluation failed ({e}); using neutral fallback score.")
        score = 5
        feedback = "Unable to auto-evaluate this answer right now; assigned a neutral score."

    return {"score": max(1, min(10, score)), "feedback": feedback}


def next_difficulty(current_difficulty: str, score: int) -> str:
    """Moves difficulty up/down/stays based on the score just achieved."""
    idx = DIFFICULTY_LEVELS.index(current_difficulty)

    if score >= SCORE_UP_THRESHOLD and idx < len(DIFFICULTY_LEVELS) - 1:
        return DIFFICULTY_LEVELS[idx + 1]
    if score <= SCORE_DOWN_THRESHOLD and idx > 0:
        return DIFFICULTY_LEVELS[idx - 1]
    return current_difficulty
