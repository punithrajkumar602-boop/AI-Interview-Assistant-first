"""
Unit tests for the interview assistant's core logic (difficulty
adaptation, fallback question bank, session state transitions).
Run with: pytest tests/
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.evaluator_node import next_difficulty
from src.question_bank import FALLBACK_QUESTIONS, generate_question
from src.agent_graph import new_state, summarize_session


def test_difficulty_increases_on_high_score():
    assert next_difficulty("easy", 8) == "medium"
    assert next_difficulty("medium", 9) == "hard"


def test_difficulty_decreases_on_low_score():
    assert next_difficulty("hard", 3) == "medium"
    assert next_difficulty("medium", 2) == "easy"


def test_difficulty_stays_at_boundaries():
    assert next_difficulty("hard", 10) == "hard"   # already at top
    assert next_difficulty("easy", 1) == "easy"     # already at bottom


def test_difficulty_stays_same_for_middle_scores():
    assert next_difficulty("medium", 5) == "medium"


def test_fallback_question_bank_has_all_difficulties():
    assert "easy" in FALLBACK_QUESTIONS
    assert "medium" in FALLBACK_QUESTIONS
    assert "hard" in FALLBACK_QUESTIONS
    assert len(FALLBACK_QUESTIONS["easy"]) > 0


def test_generate_question_falls_back_gracefully_without_api_key():
    # With no valid Groq key, this should not crash -- it should
    # fall back to the static question bank.
    question = generate_question("AI Engineer", "easy", [])
    assert isinstance(question, str)
    assert len(question) > 0


def test_new_state_has_expected_defaults():
    state = new_state("AI Engineer")
    assert state["role"] == "AI Engineer"
    assert state["difficulty"] == "easy"
    assert state["question_count"] == 0
    assert state["finished"] is False


def test_summarize_session_with_no_turns():
    state = new_state("AI Engineer")
    summary = summarize_session(state)
    assert "No questions" in summary


def test_summarize_session_with_turns():
    state = new_state("AI Engineer")
    state["turns"] = [
        {"question": "Q1", "answer": "A1", "score": 8, "feedback": "Good", "difficulty": "easy"},
        {"question": "Q2", "answer": "A2", "score": 6, "feedback": "OK", "difficulty": "medium"},
    ]
    summary = summarize_session(state)
    assert "Average score: 7.0/10" in summary
    assert "Questions answered: 2" in summary
