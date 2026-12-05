# SenseFusion — Uncertainty-Aware Sensor Outage & Fault Diagnosis (SNH-AI-04)

> When an industrial machine sensor fails, SenseFusion estimates what it would have shown, quantifies uncertainty with 90% split conformal intervals, and never presents a guess as a measurement.

## Architecture

```
KAIST (.mat/.tdms) or Seeded Simulator
  └─> 1 s Aligned Windows ─> 22 Physical Features ─> Fault Injector (6 modes)
        └─> SensorHealthMonitor ─> Reliability Score ─> CrossModalReconstructor (GBR Quantiles)
              └─> Split Conformal 90% Intervals ─> AbstentionPolicy
                    └─> ModalityMaskedClassifier ─> Advice + Repair Priority + N-Window Probation
                          └─> Provenance Trust Receipt (JSON) ─> Streamlit + Plotly Console
```

## Quick Start (Fresh Clone)

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
```

### Run Tests & Full Gate Verification

```bash
pytest -v
python scripts/verify.py
```

### Launch Dashboard

```bash
streamlit run app/streamlit_app.py
```

## Key Features
1. **Strict Provenance**: Every feature value is tagged `OBSERVED`, `INFERRED` (with 90% conformal bounds), or `UNAVAILABLE`. Zero inferred values are ever tagged `OBSERVED`.
2. **Sensor vs. Machine Fault Separation**: `SensorHealthMonitor` detects dropout, flatline, noise, clipping, drift, and packet loss (`F1 = 1.000`) without mistaking real bearing faults (`BPFI`, `BPFO`) for sensor failures.
3. **Abstention & Safe Action Advice**: Issues `Continue`, `Inspect`, or `Stop and check` (labelled as advice) and abstains when remaining sensors cannot support a decision.
4. **Repair Priority & Probation Recovery**: Ranks failed sensors by calibration-estimated uncertainty reduction and requires `N = 3` consecutive healthy windows before restoring a returning sensor.
5. **Break-it Console & Trust Receipt**: Live fault-injection switches, solid vs. dashed+band Plotly telemetry replay, Proof & Calibration tab, and downloadable JSON Trust Receipts.

## Screenshots

![Healthy Dashboard](docs/screenshots/dashboard_healthy.png)
![Break-it Mode](docs/screenshots/dashboard_breakit.png)
![Proof & Calibration](docs/screenshots/dashboard_proof.png)

See [docs/RESULTS.md](docs/RESULTS.md) for measured gate values and [docs/LIMITATIONS.md](docs/LIMITATIONS.md) for honest limitations.
