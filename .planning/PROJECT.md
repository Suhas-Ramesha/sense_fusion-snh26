# SenseFusion (SNH-AI-04)

## One-line summary
When an industrial machine sensor fails, SenseFusion estimates what it would have shown, quantifies uncertainty with 90% conformal intervals, and never presents a guess as a measurement.

## Source of Truth
- `BUILD_PLAN.md` (approved end-to-end specification)
- `config/sensors.yaml` (modalities, sampling rates, experiments A & B)
- `config/gates.yaml` (objective verification gates)

## Stack
Python 3.11, NumPy, SciPy, pandas, scikit-learn, nptdms, Streamlit, Plotly, pytest, Playwright. CPU-only, zero LLM tokens in product, zero paid APIs.
