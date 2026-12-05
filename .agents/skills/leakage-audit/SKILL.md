---
name: leakage-audit
description: "Audit SenseFusion data splits, feature extraction, calibration, and evaluation for data leakage."
---

# Leakage Audit Skill

Check every data pipeline, training script, calibration step, and evaluation script against these mandatory rules from `BUILD_PLAN.md`:

1. **Contiguous time-block splitting with gaps before fitting**:
   - Raw recordings must be split into contiguous time blocks (`train`, `cal`, `val`, `test`) with an explicit guard gap (at least 1 full window / >= 1 s) between adjacent blocks **before** any overlapping windowing, scaling, imputation, or model fitting.
   - Overlapping windows (if used) may only be generated *inside* an already-separated split, never across a split boundary.
2. **No fitting on validation/test/calibration data**:
   - Scalers, feature selectors, k-NN/GBR reconstructors, and classifiers must be fit *only* on `train`.
   - Conformal quantile thresholds and abstention thresholds must be calibrated *only* on `cal` (never on `test`).
3. **Cross-condition holdouts**:
   - Experiment A (4 modalities, 0 Nm, 3 classes): must include leave-one-severity-out evaluation.
   - Experiment B (3 modalities, 0/2/4 Nm, 5 classes): must include leave-one-load-out evaluation.
4. **Temperature confounding check**:
   - Because each condition has few recordings and temperature drifts slowly, test a **temperature-only** classifier and report its accuracy/F1 alongside the full model so any recording-ID shortcut via temperature is transparently exposed.
5. **Output format**:
   - Report PASS or FAIL with a numbered list of findings (`file:line` + explanation). Zero findings required to pass the Leakage Audit gate.
