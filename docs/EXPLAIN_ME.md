# SenseFusion — Plain-Language Architecture & 25 Interview Q&As

## Module-by-Module Guide
- `sensefusion/data/loaders.py`: Reads KAIST `.mat` (LMS Test.Lab `Signal` struct) and `.tdms` (`Log` group) files, aligns 25.6 kHz vibration/current/temperature and 51.2 kHz acoustic into 1-second windows.
- `sensefusion/data/features.py`: Extracts 22 physical features per 1-second window (RMS, peak, kurtosis, crest factor, spectral centroid, high-frequency energy ratio, channel imbalance, temperature mean/diff/slope, current THD proxy).
- `sensefusion/data/splits.py`: Splits each recording into contiguous `[train | gap | cal | gap | val | gap | test]` blocks with `gap >= 2` windows dropped at every boundary before fitting, plus leave-one-severity-out and leave-one-load-out.
- `sensefusion/data/simulator.py`: Seeded synthetic rotating-machine generator matching the exact KAIST schema for fast tests and fallback.
- `sensefusion/faults/injector.py` & `health.py`: Injects 6 sensor fault types (`dropout`, `flatline`, `noise`, `clipping`, `drift`, `packet_loss`) and detects them per channel without mistaking real machine faults for sensor faults.
- `sensefusion/models/reconstructor.py` & `abstention.py`: Compares Mean, LastValue, and k-NN baselines against Gradient Boosted Quantile Regressors (`0.05, 0.50, 0.95`) calibrated with split Conformalized Quantile Regression (CQR) on `cal_df`, plus calibration-driven abstention.
- `sensefusion/models/classifier.py`: `HistGradientBoostingClassifier` trained with 1- and 2-modality masking and availability flags.
- `sensefusion/decision/engine.py`: Rule-based maintenance advice (`Continue` / `Inspect` / `Stop and check`), uncertainty-reduction repair priority, `N`-window probation recovery, and JSON Trust Receipts.
- `app/streamlit_app.py` & `app/style.css`: Dark industrial SaaS console with Plotly dark template, physical Break-it toggles, Proof tab, and Trust Receipt download.

## 25 Interview Questions & Answers

1. **What problem does SenseFusion solve?** Predictive maintenance models silently fail or hallucinate when a sensor dies; SenseFusion reconstructs missing features with calibrated uncertainty bounds and explicit provenance.
2. **Why reconstruct features instead of raw 25.6 kHz waveforms?** Cross-modal phase alignment at 25.6–51.2 kHz is ill-posed across modalities, whereas 1-second physical features (RMS, kurtosis, spectral centroid) are low-dimensional, fast (<30 ms CPU), and directly feed fault diagnosis.
3. **How do you guarantee a guess is never shown as a measurement?** `CrossModalReconstructor` only emits `tag="INFERRED"` or `"UNAVAILABLE"`, and `build_trust_receipt` checks that `inferred_tagged_observed == 0`.
4. **Why split contiguous time blocks with gaps?** Adjacent 1-second windows in a recording are temporally correlated; random row splits leak near-identical neighbors into `test`. Dropping `gap >= 2` windows enforces temporal separation.
5. **Why is `temp_only_F1` reported?** Because each KAIST condition is a single recording and temperature drifts slowly, a classifier could identify the recording ID from temperature alone. Reporting `temp_only_F1` exposes this confounding honestly.
6. **How do you separate a real bearing fault from a sensor fault?** `SensorHealthMonitor.fit()` learns healthy-sensor envelopes across *both* Normal and real machine-fault training windows, and checks physical invariants (NaN, zero-RMS dropout, zero-diff flatline, >=32-sample zero bursts, rail clipping, per-channel drift).
7. **Why per-channel drift calibration?** Different channels (e.g., housing A vs B) can have static offsets; sharing one envelope across channels widens the span and hides real drift.
8. **How does Split Conformalized Quantile Regression (CQR) work?** We fit `q=0.05`, `0.50`, `0.95` quantile regressors on `train`, compute nonconformity scores $E_i = \max(\hat{q}_{0.05}-y_i, y_i-\hat{q}_{0.95})$ on `cal`, and shift bounds by the finite-sample $(1-\alpha)(1+1/n)$ quantile of $E_i$.
9. **Why calibrate on `cal` instead of `train` or `test`?** Calibrating on `train` under-estimates residuals (causing under-coverage), while calibrating on `test` is data leakage.
10. **What happens if `cal` is too small for the conformal rank?** `calibrate()` raises a `ValueError` if $\lceil(n+1)(1-\alpha)\rceil > n$ rather than silently clipping.
11. **When does SenseFusion abstain?** When fewer than 2 healthy modalities remain, mean reliability drops below 0.40, or conformal interval width exceeds the calibration threshold.
12. **How is Repair Priority computed?** For each failed sensor, we look up the calibration-estimated normalized interval width with and without that sensor and rank by largest uncertainty reduction.
13. **Why does a returning sensor enter Probation?** A loose wire or intermittent packet drop can look healthy for 1 window and fail again. Requiring `N = 3` consecutive healthy windows prevents premature trust.
14. **Why train the classifier with modality masking?** A classifier trained only on complete 4-modality vectors collapses when a sensor is missing or imputed imperfectly; masking 1–2 modalities during training builds robustness.
15. **Why did `KNNBaseline` beat GBR on 3/4 modalities in Exp A?** Exp A has 5 discrete steady-state recordings (165 training windows), forming tight clusters where 5-NN has very low variance. We report this honestly in `docs/LIMITATIONS.md`.
16. **Why are `0Nm_BPFO_03.tdms` and `0Nm_BPFO_10.tdms` handled specially?** Those two raw KAIST files have 0 samples in `Mod2/ai2` and `ai3`; our loader stacks only non-empty current channels.
17. **Why not invent acoustic data for 2 Nm and 4 Nm?** Per KAIST's Data in Brief, acoustic was only recorded at 0 Nm. Fabricating it would violate scientific honesty.
18. **How fast is inference?** `p95 = 26–28 ms` per 1-second window on CPU (target < 200 ms), with zero GPU and zero LLM calls.
19. **What is inside the Trust Receipt?** Window index, UTC timestamp, per-sensor states, `observed` dict, `inferred` dict with conformal bounds, `unavailable` dict, prediction/confidence, advice, repair priority, and provenance check.
20. **How do you prevent UI regressions?** `scripts/qa_playwright.py` launches Streamlit headless, verifies 0 console/page errors, tests `Run demo`, `Break-it`, `Proof`, and `Trust Receipt` flows, and captures 1440×900 screenshots.
21. **Why pin `playwright==1.49.1`?** macOS 13.2 `arm64` is unsupported by Playwright 1.65+; `1.49.1` runs Chromium 131 cleanly on this OS.
22. **Why is `advice` explicitly labelled `is_advice: True`?** Industrial safety requires human-in-the-loop accountability; SenseFusion recommends `Continue`, `Inspect`, or `Stop and check` with a reason rather than issuing autonomous actuator commands.
23. **How can a user replay their own data?** Upload any feature CSV matching `MODALITY_FEATURES` in the top bar's CSV Feature Replay uploader.
24. **What are the biggest limitations?** Single lab test rig, synthetic sensor fault injection, 5-recording Exp A sample size, and thermal drift confounding (`0.822` temp-only F1).
25. **How would you extend SenseFusion for production?** Add multi-rig/multi-day recordings to break thermal recording-ID correlation, stream features over MQTT/OPC-UA, and calibrate conformal bounds online with adaptive conformal inference.
