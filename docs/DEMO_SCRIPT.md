# SenseFusion — 4-Minute Demo Script (SNH-AI-04)

**Target duration**: 4 min 15 s (limit: 5 min)

1. **[0:00 – 0:30] Problem (30 s)**
   - Industrial predictive maintenance models fail silently when a sensor drops out or drifts — or worse, present imputed guesses as real measurements.
   - SenseFusion's rule: **never present a guess as a measurement**. Every value is `OBSERVED`, `INFERRED` (with 90% conformal bounds), or `UNAVAILABLE`.

2. **[0:30 – 2:00] Live Outage Demo ("Kill a Sensor", 90 s)**
   - Open the SenseFusion console (`streamlit run app/streamlit_app.py`) on real KAIST `0Nm_BPFI_03` data.
   - Click **Run demo** (or toggle **Kill Vibration** on the Break-it Control Board).
   - Point out the Vibration card turning amber (`INFERRED` with `[lower, upper]` conformal interval, `0%` reliability) while the Plotly chart switches from solid green (`OBSERVED`) to dashed amber + shaded 90% conformal band.

3. **[2:00 – 2:45] Uncertainty, Abstention & Safe Action Advice (45 s)**
   - Show the **Machine State & Safe Action Advice** panel (`Continue` / `Inspect` / `Stop and check`, explicitly labelled as advice).
   - Toggle 3 sensors off to trigger **Abstention**: SenseFusion refuses to guess and recommends `Stop and check`.

4. **[2:45 – 3:25] Recovery & Repair Priority (40 s)**
   - Show **Repair Priority**: ranks failed sensors by calibration-estimated uncertainty reduction.
   - Restore Vibration: show **Probation** (`N = 3` consecutive healthy windows required before returning to `OBSERVED` trust).
   - Open **Trust Receipt (JSON)** tab and download the provenance receipt.

5. **[3:25 – 4:10] Proof Tab & Honest Limits (45 s)**
   - Open **Proof & Calibration** tab: show 90% conformal coverage (`89.1%`), macro-F1 improvement over mean-fill, and the exposed `temp_only_F1` leakage check (`0.822`).
   - Summarize honest limits from `docs/LIMITATIONS.md` (single test rig, injected sensor faults, 5-NN vs GBR on small steady-state clusters).
