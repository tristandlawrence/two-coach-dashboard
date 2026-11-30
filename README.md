# Two-coach dashboard

One dashboard and two coaches (recover, Oura-style; push, Whoop-style) built from Whoop and Oura data.
Code and instructions only: personal data is kept out of this repo (see RUNBOOK.md).

- `RUNBOOK.md`: how a run works, step by step.
- `docs/`: requirements, coach rules and trial tests.
- `daily.py`: runs `ingest.py` → `engine.py` → `analyse.py` → `trends.py` → `sleep_phases.py` → `focus_check.py`.

Expects `data/`, `dash/` and `raw/` alongside the code. On Tristan's Mac they are symlinks into his personal OneDrive (see RUNBOOK.md). Needs Python 3 with pandas and numpy.
