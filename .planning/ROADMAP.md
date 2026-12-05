# SenseFusion Roadmap

- **Phase 0: Setup** — `AGENTS.md`, pinned `requirements.txt`, `PROGRESS.md`, `DECISIONS.md`, `config/gates.yaml`, `config/sensors.yaml`, `.agents/skills/leakage-audit/SKILL.md`, `.agents/agents/`.
- **Phase 1: Data** — Inventory KAIST files, `docs/DATA.md`, `.mat`/`.tdms` loaders, 1 s aligned windows, feature extraction, leakage-safe contiguous splits with gaps + leave-one-load-out / leave-one-severity-out, seeded simulator.
- **Phase 2: Faults & Health** — Sensor fault injector (dropout, flatline, noise, clipping, drift, packet loss, two-sensor failures), health monitor & reliability score, machine-fault vs sensor-fault discrimination tests.
- **Phase 3: Reconstruction** — Baselines (mean, last value, k-NN), gradient-boosted quantile regressors for every 1- and 2-sensor outage, split conformal calibration, abstention threshold from calibration data.
- **Phase 4: Decision** — Modality-masked classifier, ablation (all sensors vs mean fill vs last value vs reconstruction), safe action advice, uncertainty-reduction repair priority, N-window probation recovery, provenance trust receipt.
- **Phase 5: Dashboard** — Custom-styled dark SaaS Streamlit + Plotly UI (`app/style.css`, `app/streamlit_app.py`), sensor cards, solid/dashed+band replay chart, physical Break-it control board, CSV replay, Run demo, event log, Trust receipt & Proof tabs, Playwright visual QA at 1440×900.
- **Phase 6: Verification Loop** — `scripts/verify.py` producing `docs/RESULTS.md`, 2 clean consecutive passes, `judge` subagent review & top-3 fixes, re-verify.
- **Phase 7: Submission** — `README.md`, `docs/DISCLOSURE.md`, `docs/LIMITATIONS.md`, `docs/DEMO_SCRIPT.md`, `docs/EXPLAIN_ME.md`, `docs/SenseFusion_SNH26.pdf`, fresh-clone check.
