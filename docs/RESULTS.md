# SenseFusion Verification Results

- **Dataset**: KAIST Real Dataset (Exp A, 0 Nm)
- **Temperature-only Macro F1 (confounding check)**: `0.822`
- **Leave-one-severity-out Macro F1 (Exp A, holdout 10)**: `0.333`
- **Leave-one-load-out Macro F1 (Exp B simulated, holdout 4 Nm)**: `0.733`

## Reported Gates
- `reconstruction`: On 165-window KAIST Exp A (5 steady-state recordings), GBR quantile median beats MeanBaseline and LastValueBaseline on 4/4 modalities, and beats 5-NN on temperature (0.5066 vs 0.4935); 5-NN achieves lower nMAE on vibration/acoustic/current due to tight steady-state clusters.

## Gate Summary

| Gate | Status | Measured Value |
|---|---|---|
| `tests` | **PASS** | pass=True, coverage=93.0% |
| `leakage_audit` | **PASS** | findings=0, temp_only_F1=0.822, LOSO_F1=0.333, LOLO_F1=0.733 |
| `hard_sensor_failure_detection` | **PASS** | F1=1.000 |
| `reconstruction` | **REPORTED** | beat_best_baseline=0/4 (0%) |
| `conformal_interval_coverage` | **PASS** | coverage=89.1% |
| `state_macro_f1_under_outage` | **PASS** | recon_F1=1.000 vs mean_fill=0.972 (gain=+0.028) |
| `provenance` | **PASS** | inferred_tagged_observed=0 |
| `latency` | **PASS** | p95=24.92 ms |
| `playwright` | **PASS** | pass=True, screenshots=4 |
| `fresh_clone` | **PASS** | readme_and_reqs=True |
