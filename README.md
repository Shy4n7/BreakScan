# BreakScan — AI-Powered Impact Analysis

> Built with IBM Bob · IBM Bob Hackathon 2026

Predict what breaks before you change code.

BreakScan uses IBM Bob's full-repository reasoning to produce a ranked impact report — direct crashes, behavioral failures, and confirmed safe files — color-coded and ready in seconds.

---

## Demo

[Watch Demo on Loom](https://www.loom.com/share/e1da4a232c9f40d587be5c565b3ab466)

**Change analyzed:** Remove `lag_7` from `FEATURE_COLS` in `lib/predict_forecast.py`

| Severity | Count | Example |
|----------|-------|---------|
| Direct Breaks | 8 | `api/forecast.py` crashes with shape mismatch |
| Indirect Breaks | 9 | 7 test files pass but miss the production bug |
| Safe | 20+ | `api/anomalies.py`, `frontend/`, `server.py` |

**Summary:** Removing `lag_7` breaks all 3 forecast API endpoints, invalidates all 60 trained models, and creates silent test failures across 7 test files that will pass but not catch the production bug.

---

## Why This Matters

When a developer changes a function, column name, or API route — things break silently.

Static analysis tools catch import errors. They don't catch:
- A model trained on 10 features receiving 9 at inference
- Test mocks that pass but don't reflect production behavior
- An API endpoint two hops away from the changed function

BreakScan uses Bob to reason about behavioral impact across the entire codebase — not just import tracing.

---

## How It Works

```
Developer describes a change
        |
BreakScan scans the repo (file tree + AST imports + AGENTS.md rules)
        |
Generates a context-rich prompt for IBM Bob
        |
Bob reasons across the full codebase
        |
BreakScan parses Bob's response
        |
Color-coded impact report: Direct Breaks / Indirect Breaks / Safe
```

---

## Setup

```bash
git clone https://github.com/Shy4n7/BreakScan
cd BreakScan
pip install streamlit
streamlit run app.py
```

---

## Usage

1. Enter your repository path
2. Enter the file you want to change (optional but recommended)
3. Describe the change in plain English
4. Click Analyze Impact — BreakScan generates a Bob-ready prompt
5. Paste the prompt into IBM Bob
6. Paste Bob's response back into BreakScan
7. Click Parse & Display Report

---

## Architecture

```
BreakScan/
├── app.py                  # Streamlit UI — input, prompt generation, parser, cards
├── context_gatherer.py     # Repo scanner — file tree, AST imports, AGENTS.md reader
└── requirements.txt        # streamlit only
```

**context_gatherer.py** does the heavy lifting:
- Scans entire repo file tree
- Parses Python imports with the `ast` module — builds bidirectional dependency map
- Reads `AGENTS.md` and `.bob/rules-*/` files for architectural context
- Injects target file content and all direct dependent file contents into the prompt

**app.py** handles:
- Prompt generation with full repo context injected
- Regex parser for Bob's structured IMPACT REPORT format
- Edge case: SAFE items containing "but will be incompatible" are auto-promoted to INDIRECT BREAKS
- Markdown export of the full report

---

## What Bob Does That Grep Cannot

Grep finds where a function is imported.

Bob reasons that:
- A model trained on a specific feature set breaks at inference even if the import chain looks intact
- Test files that mock the old behavior will pass but silently miss the production failure
- An API endpoint affected two hops away is still a direct break for the end user

---

## Demo Target

Analyzed against: https://github.com/Shy4n7/DemandSense

A production ML demand forecasting system — XGBoost + Isolation Forest,
deployed on Vercel with 20 products, 60 trained models, and a full React frontend.

---

## Tech Stack

| Layer | Technology |
|-------|------------|
| UI | Streamlit |
| Repo Analysis | Python ast, os.walk |
| AI Reasoning | IBM Bob (Roo Code) |
| Parsing | Python re |
| Language | Python 3.11+ |

---

## Bob's Role

Bob was used to:
1. Analyze the DemandSense repository and generate AGENTS.md with non-obvious architectural discoveries
2. Write context_gatherer.py — the repo scanning and dependency mapping engine
3. Write app.py — the full Streamlit application with parser
4. Perform live impact analysis across 3 real change scenarios during development

All Bob sessions are documented in bob_session_export/.
