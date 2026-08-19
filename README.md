# AI Interview Assistant (Agentic AI)

An adaptive mock-interview agent that asks role-specific technical questions, scores your
answers in real time, and adjusts difficulty on the fly — getting harder when you do well,
easier when you don't. Every session is persisted to SQLite so you can review past performance.

## Why this project matters

Most fresher chatbot projects are single-turn Q&A. This one is a **multi-step agent** built
with LangGraph: it maintains state across turns, makes a decision (difficulty adjustment)
based on the outcome of a previous step, and persists memory across sessions — the core
pattern behind real agentic AI systems.

## Features

- 🎯 **Adaptive difficulty** — question difficulty increases/decreases based on your score
- 🤖 **LLM-generated questions** — Groq Llama 3.1 generates fresh, role-specific questions each turn
- 🛡️ **Graceful fallback** — if the LLM call fails, a static question bank keeps the session running
- 📊 **Real-time scoring & feedback** — 1-10 score plus constructive feedback per answer
- 💾 **Persistent session memory** — every question, answer, score, and feedback stored in SQLite
- 📋 **Session summary report** — average score, difficulty progression, per-question breakdown
- 🐳 Fully Dockerized

## Architecture

```mermaid
graph TD
A[Start: Select Role] --> B[Generate Question - LLM]
B --> C[User Types Answer]
C --> D[Evaluate Answer - LLM Scoring]
D --> E{Score >= 7?}
E -->|Yes| F[Increase Difficulty]
E -->|No, Score <= 4| G[Decrease Difficulty]
E -->|Otherwise| H[Keep Same Difficulty]
F --> I[Log Turn to SQLite]
G --> I
H --> I
I --> J{5 Questions Done?}
J -->|No| B
J -->|Yes| K[Generate Session Summary]
K --> L[Save Final Summary to SQLite]
```

## Tech Stack

| Layer | Technology |
|---|---|
| Agent orchestration | LangGraph |
| LLM | Groq Llama 3.1 8B Instant |
| Session memory | SQLite |
| Frontend | Streamlit (chat interface) |
| Deployment | Docker |

## Project Structure

```
ai-interview-assistant/
├── src/
│   ├── config.py           # settings, difficulty thresholds, env vars
│   ├── question_bank.py     # LLM question generation + static fallback
│   ├── evaluator_node.py    # LLM answer scoring + difficulty adjustment logic
│   ├── memory_store.py      # SQLite session/turn persistence
│   ├── agent_graph.py       # LangGraph state machine + session summary
│   └── app.py                # Streamlit chat UI
├── tests/
│   └── test_agent_graph.py  # unit tests for difficulty logic, fallback, summaries
├── screenshots/              # add app screenshots here
├── requirements.txt
├── Dockerfile
├── .env.example
└── .gitignore
```

## Setup

```bash
# 1. Clone the repo
git clone https://github.com/Punithrajkumar602-boop/ai-interview-assistant.git
cd ai-interview-assistant

# 2. Create virtual environment (Python 3.11 recommended)
py -3.11 -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Mac/Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Add your Groq API key
copy .env.example .env
# then edit .env and paste your key (get one free at console.groq.com/keys)

# 5. Run the app
py -m streamlit run src/app.py
```

## Run with Docker

```bash
docker build -t ai-interview-assistant .
docker run -p 8501:8501 --env-file .env ai-interview-assistant
```

Then open **http://localhost:8501**

## Running Tests

```bash
pytest tests/
```

## How It Works

1. Select a role (AI Engineer, ML Engineer, NLP Engineer, Data Scientist) and start a session
2. The agent generates a question at "easy" difficulty via the LLM
3. You type your answer in the chat box
4. The LLM scores your answer 1-10 with feedback
5. Based on the score, difficulty moves up, down, or stays the same for the next question
6. After 5 questions, you get a full session summary: average score, difficulty progression,
   and per-question breakdown
7. Every turn is logged to SQLite — past sessions are listed in the sidebar

## Screenshots

*(Add screenshots after your first local run — drag PNGs into `/screenshots` and reference below)*

```
![Interview in Progress](screenshots/interview_progress.png)
![Session Summary](screenshots/session_summary.png)
```

## Demo Video

*(Record a 1-2 minute walkthrough: start an interview → answer 2-3 questions at different
quality levels → show difficulty adapting → show the final summary report. Upload to YouTube
(unlisted) or Loom and link it here.)*

`Demo video: [add your link here]`

## Future Improvements

- Add voice input/output (Whisper + TTS) for a fully spoken mock interview
- Add a "compare against past sessions" view to track improvement over time
- Support custom question banks uploaded by the user (e.g. company-specific interview guides)

## Author

**Punith Raj** — AI/ML Engineer
[Portfolio](https://punithraj-ai.netlify.app) | [GitHub](https://github.com/Punithrajkumar602-boop)
