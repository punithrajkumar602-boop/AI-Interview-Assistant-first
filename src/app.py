"""
Streamlit frontend for the AI Interview Assistant.
Conducts a mock technical interview: generates questions, scores answers,
adapts difficulty in real time, and stores the full session in SQLite.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st

from src.agent_graph import generate_question_node, evaluate_answer_node, new_state, summarize_session
from src.memory_store import create_session, log_turn, finish_session, get_all_sessions, get_session_turns
from src.config import QUESTIONS_PER_SESSION

st.set_page_config(page_title="AI Interview Assistant", layout="centered")
st.title("🎤 AI Interview Assistant")
st.caption("An adaptive mock interview agent: gets harder when you do well, "
           "easier when you don't, and tracks every session in SQLite.")

# --- Session state initialization ---
if "interview_state" not in st.session_state:
    st.session_state.interview_state = None
if "session_id" not in st.session_state:
    st.session_state.session_id = None
if "awaiting_answer" not in st.session_state:
    st.session_state.awaiting_answer = False

# --- Sidebar: start new interview ---
with st.sidebar:
    st.header("New Interview")
    role = st.selectbox("Select role", ["AI Engineer", "ML Engineer", "NLP Engineer", "Data Scientist"])
    if st.button("Start Interview", type="primary"):
        st.session_state.interview_state = new_state(role)
        st.session_state.session_id = create_session(role)
        st.session_state.awaiting_answer = False
        st.rerun()

    st.divider()
    st.subheader("Past Sessions")
    sessions = get_all_sessions()
    if sessions:
        for s in sessions[:10]:
            status = "✅ Finished" if s["finished_at"] else "🟡 In progress"
            st.text(f"#{s['id']} — {s['role']} ({status})")
    else:
        st.caption("No past sessions yet.")

# --- Main interview flow ---
state = st.session_state.interview_state

if state is None:
    st.info("👈 Select a role and click **Start Interview** to begin.")
    st.stop()

if state["finished"]:
    st.success("Interview complete!")
    summary = summarize_session(state)
    st.text(summary)
    if st.session_state.session_id:
        finish_session(st.session_state.session_id, summary)
    if st.button("Start a New Interview"):
        st.session_state.interview_state = None
        st.session_state.session_id = None
        st.rerun()
    st.stop()

# Progress bar
st.progress(state["question_count"] / QUESTIONS_PER_SESSION,
            text=f"Question {state['question_count'] + 1} of {QUESTIONS_PER_SESSION} — "
                 f"Difficulty: {state['difficulty'].upper()}")

# Show past turns in this session (chat-style history)
for turn in state["turns"]:
    with st.chat_message("assistant"):
        st.write(f"**[{turn['difficulty'].upper()}]** {turn['question']}")
    with st.chat_message("user"):
        st.write(turn["answer"])
    with st.chat_message("assistant"):
        st.write(f"Score: **{turn['score']}/10** — {turn['feedback']}")

# Generate next question if we don't have one pending
if not state["current_question"]:
    with st.spinner("Generating question..."):
        state = generate_question_node(state)
        st.session_state.interview_state = state

with st.chat_message("assistant"):
    st.write(f"**[{state['difficulty'].upper()}]** {state['current_question']}")

answer = st.chat_input("Type your answer here...")

if answer:
    state["current_answer"] = answer
    with st.spinner("Evaluating your answer..."):
        state = evaluate_answer_node(state)

    last_turn = state["turns"][-1]
    log_turn(
        st.session_state.session_id,
        last_turn["question"], last_turn["answer"],
        last_turn["score"], last_turn["feedback"], last_turn["difficulty"],
    )

    state["current_question"] = ""  # clear so next question generates
    st.session_state.interview_state = state
    st.rerun()
