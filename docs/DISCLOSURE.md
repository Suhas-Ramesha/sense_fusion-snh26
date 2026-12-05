# SenseFusion — Third-Party Technology & AI Disclosure

## Dataset
- **KAIST Rotating Machine Dataset**: "Vibration, Acoustic, Temperature, and Motor Current Dataset of Rotating Machine Under Varying Load Conditions for Fault Diagnosis", Mendeley Data (`https://data.mendeley.com/datasets/ztmf3m7h5x`, DOI: `10.17632/ztmf3m7h5x.6`), licensed under **CC BY 4.0**.

## Software Libraries (CPU-Only, Open Source)
- Python 3.11, NumPy, SciPy, pandas, scikit-learn (`HistGradientBoostingClassifier`, `GradientBoostingRegressor`, `KNeighborsRegressor`), `nptdms`, `PyYAML`, Streamlit, Plotly, `pytest`, `pytest-cov`, Playwright.
- **Zero LLM tokens in the product**: SenseFusion's runtime pipeline uses zero LLM calls, zero paid APIs, and zero GPU.

## Development & Agent Tooling Used
- **Google Antigravity** (agentic IDE & subagents: `leakage-auditor`, `judge`).
- **GSD Core** (`@opengsd/gsd-core`), **Matt Pocock engineering skills** (`tdd`, `diagnosing-bugs`, `code-review`, `codebase-design`, `domain-modeling`), **Anthropic skills** (`frontend-design`, `webapp-testing`).
- **CodeRabbit CLI** (automated pre-commit code review), **agentmemory**, and **graphifyy**.
