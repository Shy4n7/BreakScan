# BreakScan

**Describe a code change and get a report of what it would break, using repository context from Python's `ast` module and reasoning from IBM Bob.**

Built for the IBM Bob Hackathon 2026.

![BreakScan impact report for removing lag_7 from DemandSense](demo/demo.PNG)

[Watch the demo on Loom](https://www.loom.com/share/e1da4a232c9f40d587be5c565b3ab466)

## Why

Import checkers find direct links between files. They do not notice that a model trained on 10 features will fail when it receives 9, or that a test using a mock still passes while the real endpoint is broken. BreakScan collects the context an AI assistant needs to reason about effects like these.

## Features

- **Repository scan** that lists files and skips folders such as `node_modules` and `.venv`
- **Dependency map** of which Python files import the target file, and which files it imports
- **Ready-made prompt** with the file tree, dependencies, related tests, project rules and source code
- **Colour-coded report** that groups files into direct breaks, indirect breaks and safe
- **Markdown export** of the finished report

## How it works

```mermaid
flowchart TD
    A[Describe the change] --> B[Scan files and imports]
    B --> C[Build prompt]
    C -->|You copy and paste| D[IBM Bob]
    D -->|You paste the reply back| E[Parse report]
    E --> F[Direct breaks, indirect breaks, safe]
```

BreakScan does not call an AI model itself. You paste the prompt into Bob, then paste the reply back.

## Tech stack

Python (`ast`, `os.walk`, `re`), Streamlit, IBM Bob

## How to run

You need Python 3.10 or newer.

```bash
git clone https://github.com/Shy4n7/BreakScan.git
cd BreakScan
pip install -r requirements.txt
streamlit run app.py
```

1. Enter the repository path, the file you plan to change, and a description of the change.
2. Click **Analyze Impact** and copy the prompt into IBM Bob.
3. Paste the reply into BreakScan and click **Parse & Display Report**.

To print the collected context without the web app:

```bash
python context_gatherer.py <repo_path> [target_file]
```

## Example result

The change was removing `lag_7` from `FEATURE_COLS` in [DemandSense](https://github.com/Shy4n7/DemandSense). Bob reported:

| Group | Count | Example |
|---|---|---|
| Direct breaks | 8 | `api/forecast.py` fails with a feature count mismatch |
| Indirect breaks | 9 | 7 test files that still pass but miss the problem |
| Safe | 20+ | `api/anomalies.py`, `server.py` |

The full report is in [`examples/sample_report.md`](examples/sample_report.md). These are the model's predictions. They were not checked by making the change and running the code.

## Limitations

- Import tracing covers Python only, and does not follow relative imports by level.
- Files that import the target are cut to 2,000 characters each in the prompt.
- The parser expects Bob's reply in the exact format the prompt asks for.

## How Bob was used

IBM Bob wrote most of `context_gatherer.py` and `app.py` during the hackathon, and ran the impact analyses. The session log is in [`bob_session_export/`](bob_session_export/bob_session_log.md).

## What I learned

- An AI model gives a more useful impact report when it gets the import graph, tests and project rules along with the source.
- Asking for a strict output format makes a free-text reply easy to parse.
- Streamlit reruns the whole script on every click, so results have to be kept in session state.

## License

[MIT](LICENSE)
