"""
Streamlit dashboard: upload a PDF, run evaluation questions against it,
and see faithfulness/relevancy scores, guardrail flags, cost, and latency
for every query — plus historical trends across runs.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import json
import time
import streamlit as st
import pandas as pd

from src.rag_pipeline import RAGPipeline
from src.evaluator import evaluate_single
from src.guardrails import run_guardrails
from src.cost_tracker import log_query, fetch_all_logs, init_db
from src.config import EVAL_DATASET_PATH

st.set_page_config(page_title="RAG Evaluation & Guardrails Pipeline", layout="wide")
init_db()

st.title("🔍 RAG Evaluation & Guardrails Pipeline")
st.caption("Upload a PDF, run your eval question set against it, and get faithfulness, "
           "relevancy, guardrail, cost, and latency scores for every answer.")

# --- Sidebar: PDF upload + question source ---
with st.sidebar:
    st.header("Setup")
    uploaded_pdf = st.file_uploader("Upload a PDF", type=["pdf"])
    use_sample_questions = st.checkbox("Use sample eval_dataset.json questions", value=True)
    custom_question = st.text_input("Or ask a single custom question")
    run_button = st.button("Run Evaluation", type="primary")

if run_button:
    if not uploaded_pdf:
        st.error("Please upload a PDF first.")
        st.stop()

    with open("temp_uploaded.pdf", "wb") as f:
        f.write(uploaded_pdf.read())

    with st.spinner("Building RAG pipeline (chunking + embedding)..."):
        pipeline = RAGPipeline("temp_uploaded.pdf")

    questions = []
    if use_sample_questions:
        with open(EVAL_DATASET_PATH) as f:
            dataset = json.load(f)
        questions = [(qa["question"], qa["ground_truth"]) for qa in dataset["qa_pairs"]]
    if custom_question:
        questions.append((custom_question, None))

    if not questions:
        st.warning("No questions to run. Check the sample dataset box or enter a custom question.")
        st.stop()

    results_table = []
    progress = st.progress(0)

    for i, (question, ground_truth) in enumerate(questions):
        start = time.time()
        rag_result = pipeline.query(question)
        latency_ms = round((time.time() - start) * 1000, 2)

        eval_result = evaluate_single(
            question=question,
            answer=rag_result["answer"],
            contexts=rag_result["contexts"],
            ground_truth=ground_truth,
        )
        guard_result = run_guardrails(rag_result["answer"])

        # Rough token estimate (word count as proxy; swap for a real tokenizer if needed)
        input_tokens = len(question.split()) + sum(len(c.split()) for c in rag_result["contexts"])
        output_tokens = len(rag_result["answer"].split())
        est_cost = log_query(question, latency_ms, input_tokens, output_tokens, eval_result)

        results_table.append({
            "Question": question,
            "Answer": rag_result["answer"][:120] + ("..." if len(rag_result["answer"]) > 120 else ""),
            "Faithfulness": eval_result["faithfulness"],
            "Relevancy": eval_result["relevancy"],
            "Scoring Method": eval_result["scoring_method"],
            "Hallucination?": "⚠️ Yes" if eval_result["hallucination_flag"] else "✅ No",
            "Guardrails Passed": "✅ Yes" if guard_result["passed"] else "⚠️ No",
            "Latency (ms)": latency_ms,
            "Est. Cost ($)": est_cost,
        })
        progress.progress((i + 1) / len(questions))

    st.success(f"Evaluated {len(questions)} questions.")
    df = pd.DataFrame(results_table)
    st.dataframe(df, use_container_width=True)

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Avg Faithfulness", round(df["Faithfulness"].mean(), 2))
    col2.metric("Avg Relevancy", round(df["Relevancy"].mean(), 2))
    col3.metric("Avg Latency (ms)", round(df["Latency (ms)"].mean(), 1))
    col4.metric("Total Est. Cost ($)", round(df["Est. Cost ($)"].sum(), 5))

st.divider()
st.subheader("📊 Historical Query Logs")
logs = fetch_all_logs()
if logs:
    st.dataframe(pd.DataFrame(logs), use_container_width=True)
else:
    st.info("No historical logs yet. Run an evaluation above to populate this table.")
