# SenseFusion — Uncertainty-Aware Sensor Outage & Fault Diagnosis (SNH-AI-04)

> **When an industrial machine sensor fails, SenseFusion estimates what it would have shown, quantifies uncertainty with 90% split conformal intervals, and never presents a guess as a measurement.**

![SenseFusion Console](docs/screenshots/react_healthy.png)

---

## Core Capabilities

1. **Strict Provenance Tagging (`OBSERVED` / `INFERRED` / `UNAVAILABLE`)** — Reconstructed values are always tagged `INFERRED` with `[lower, upper]` conformal bounds; zero inferred values are ever tagged `OBSERVED`.
2. **Sensor Fault vs. Machine Fault Separation** — `SensorHealthMonitor` detects `dropout`, `flatline`, `noise`, `clipping`, `drift`, and `packet_loss` (`F1 = 1.000`) without mistaking real bearing cracks (`BPFI`, `BPFO`) for sensor failures.
3. **90% Split Conformal Intervals & Abstention** — Gradient Boosted Quantile Regressors (`0.05`, `0.50`, `0.95`) calibrated via Split Conformalized Quantile Regression (CQR) achieve `89.1%` coverage on KAIST Exp A and `91.6%` on UCI AI4I 2020. When `< 2` healthy sensors remain or uncertainty is too high, SenseFusion abstains and advises **`Stop and check`**.
4. **Uncertainty-Ranked Repair Priority & Probation Recovery** — Ranks failed sensors by calibration-estimated uncertainty reduction and requires `N = 3` consecutive healthy windows (`PROBATION 1/3 → 2/3 → HEALTHY`) before trusting a returning sensor again.
5. **Interactive Break-it Console, Spotlight Tutorial & Trust Receipts** — React + FastAPI console (plus Streamlit fallback) featuring live streaming, narrated demo, spotlight-dimmed guided tutorial, 10-question plain-English FAQ drawer, broken-sensor waveform oscilloscope, CSV replay, and downloadable JSON Trust Receipts.

---

## Architecture

```
KAIST (.mat / .tdms) · UCI AI4I 2020 · Seeded Simulator
  └─> 1 s Aligned Windows ─> 22 Physical Features ─> Fault Injector (6 modes)
        └─> SensorHealthMonitor ─> CrossModalReconstructor (GBR Quantiles)
              └─> Split Conformal 90% Intervals ─> AbstentionPolicy
                    └─> ModalityMaskedClassifier ─> Advice + Repair Priority + Probation
                          └─> Provenance Trust Receipt (JSON) ─> FastAPI + React UI
```

---

## Datasets Included (`data/sample/` & `data/external/`)

| Experiment | Dataset | Modalities | Recordings / Rows | Classes |
|---|---|---|---|---|
| **Exp A** | KAIST Rotating Machine (`0 Nm`) | Vibration, Acoustic, Temperature, Current | 5 recordings (300 1s windows) | `Normal`, `BPFI`, `BPFO` |
| **Exp B** | KAIST Rotating Machine (`0/2/4 Nm`) | Vibration, Temperature, Current | 45 recordings (2,700 1s windows) | `Normal`, `BPFI`, `BPFO`, `Misalign`, `Unbalance` |
| **Exp C** | UCI AI4I 2020 (External Validation) | Air Temp, Process Temp, Speed, Torque | 10,000 cycles | `Normal`, `HDF`, `PWF`, `OSF`, `TWF` |

*(Raw KAIST `.mat`/`.tdms` archives in `data/raw/` are excluded from git via `.gitignore`; pre-extracted feature tables in `data/sample/` and `data/external/ai4i2020.csv` allow instant startup on a fresh clone.)*

---

## Quick Start (Fresh Clone)

### 1. Python Environment
```bash
git clone https://github.com/Suhas-Ramesha/sense_fusion-snh26.git
cd sense_fusion-snh26
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Build the React Frontend
```bash
cd frontend
npm install
npm run build
cd ..
```

### 3. Run the React + FastAPI Console (Recommended)
```bash
.venv/bin/python -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```
Open **`http://127.0.0.1:8000`** in your browser.

*(Optional Streamlit fallback: `.venv/bin/streamlit run app/streamlit_app.py`)*

---

## Verification & Benchmarks

```bash
# Run unit & integration tests (19 tests, ~93% core coverage)
.venv/bin/pytest -v

# Run full gate suite (writes docs/RESULTS.md)
.venv/bin/python scripts/verify.py

# Run external UCI AI4I 2020 benchmark
.venv/bin/python scripts/benchmark_ai4i2020.py
```

### Screenshots
| Break-it Mode (Exp B · 45 Recordings) | Spotlight Guided Tutorial |
|---|---|
| ![Break-it Exp B](docs/screenshots/react_breakit_exp_b.png) | ![Spotlight Tutorial](docs/screenshots/react_tutorial_spotlight.png) |

---

## Documentation
- [docs/RESULTS.md](docs/RESULTS.md) — Measured gate outcomes and cross-condition metrics
- [docs/LIMITATIONS.md](docs/LIMITATIONS.md) — Honest limitations and thermal confounding disclosure
- [docs/DISCLOSURE.md](docs/DISCLOSURE.md) — Dataset license (CC BY 4.0) and third-party libraries
- [docs/DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md) — 4-minute hackathon presentation script
- [docs/EXPLAIN_ME.md](docs/EXPLAIN_ME.md) — Module-by-module guide and 25 interview Q&As
