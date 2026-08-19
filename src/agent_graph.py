"""
LangGraph state machine powering the interview agent.

Flow:
  generate_question -> (wait for user answer, handled by Streamlit) ->
  evaluate_answer -> adjust_difficulty -> generate_question (loop) ->
  ... until QUESTIONS_PER_SESSION reached -> summarize_session

Note: langgraph is imported lazily inside build_graph() rather than at
module level. The Streamlit app only needs the individual node functions
(generate_question_node, evaluate_answer_node) since a human answer has
to arrive between steps -- it never calls build_graph() directly. Keeping
the import lazy means a langgraph version/environment issue can't break
question generation, scoring, or the rest of the app.
"""
from typing import TypedDict, List

from src.question_bank import generate_question
from src.evaluator_node import evaluate_answer, next_difficulty
from src.config import QUESTIONS_PER_SESSION


class InterviewState(TypedDict):
    role: str
    difficulty: str
    asked_questions: List[str]
    current_question: str
    current_answer: str
    turns: List[dict]          # history: {question, answer, score, feedback, difficulty}
    question_count: int
    finished: bool


def generate_question_node(state: InterviewState) -> InterviewState:
    question = generate_question(state["role"], state["difficulty"], state["asked_questions"])
    state["current_question"] = question
    state["asked_questions"].append(question)
    return state


def evaluate_answer_node(state: InterviewState) -> InterviewState:
    result = evaluate_answer(state["current_question"], state["current_answer"])
    state["turns"].append({
        "question": state["current_question"],
        "answer": state["current_answer"],
        "score": result["score"],
        "feedback": result["feedback"],
        "difficulty": state["difficulty"],
    })
    state["difficulty"] = next_difficulty(state["difficulty"], result["score"])
    state["question_count"] += 1
    state["finished"] = state["question_count"] >= QUESTIONS_PER_SESSION
    return state


def build_graph():
    """
    Builds the LangGraph state machine. Note: because this app needs a
    human answer between question and evaluation (not fully autonomous),
    the Streamlit app calls generate_question_node and evaluate_answer_node
    directly rather than running the whole graph in one .invoke() call.
    This function is provided so the same nodes can be wired into a fully
    autonomous graph (e.g. for automated batch testing) if needed.
    """
    from langgraph.graph import StateGraph, END

    graph = StateGraph(InterviewState)
    graph.add_node("generate_question", generate_question_node)
    graph.add_node("evaluate_answer", evaluate_answer_node)

    graph.set_entry_point("generate_question")
    graph.add_edge("generate_question", "evaluate_answer")

    def should_continue(state: InterviewState):
        return END if state["finished"] else "generate_question"

    graph.add_conditional_edges("evaluate_answer", should_continue)

    return graph.compile()


def new_state(role: str) -> InterviewState:
    return {
        "role": role,
        "difficulty": "easy",
        "asked_questions": [],
        "current_question": "",
        "current_answer": "",
        "turns": [],
        "question_count": 0,
        "finished": False,
    }


def summarize_session(state: InterviewState) -> str:
    """Generates a plain-text summary report of the whole session."""
    if not state["turns"]:
        return "No questions were answered in this session."

    scores = [t["score"] for t in state["turns"]]
    avg_score = round(sum(scores) / len(scores), 1)

    lines = [
        f"Interview Summary — Role: {state['role']}",
        f"Questions answered: {len(state['turns'])}",
        f"Average score: {avg_score}/10",
        f"Final difficulty reached: {state['difficulty']}",
        "",
        "Per-question breakdown:",
    ]
    for i, turn in enumerate(state["turns"], 1):
        lines.append(
            f"{i}. [{turn['difficulty']}] Score: {turn['score']}/10 — {turn['feedback']}"
        )

    return "\n".join(lines)
