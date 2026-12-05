# SenseFusion — Agent Instructions

- Build specification: `BUILD_PLAN.md`
- Primary code surface: `app/streamlit_app.py` (Streamlit UI) backed by `sensefusion/`
- Python environment: `.venv/bin/python` (Python 3.11)

## Agent skills

### Issue tracker

Issues and specs are tracked as local markdown files under `.scratch/<feature>/`. See `docs/agents/issue-tracker.md`.

### Domain docs

Single-context layout (`GLOSSARY.md` and `docs/adr/` at the repo root). See `docs/agents/domain.md`.
