"""TDD tests for Phase 4 (modality-masked classifier, advice, repair priority, recovery, trust receipt)."""

import numpy as np
import pandas as pd
import pytest
from sklearn.metrics import f1_score

from sensefusion.data.simulator import simulate_recording
from sensefusion.data.features import extract_windows_dataframe, MODALITY_FEATURES
from sensefusion.data.splits import split_contiguous_blocks
from sensefusion.models.reconstructor import MeanBaseline, CrossModalReconstructor
from sensefusion.models.classifier import ModalityMaskedClassifier
from sensefusion.decision.engine import (
    advise_action,
    rank_repair_priority,
    RecoveryTracker,
    build_trust_receipt,
)


@pytest.fixture(scope="module")
def decision_artifacts():
    cids = ["0Nm_Normal", "0Nm_BPFI_03", "0Nm_BPFI_10", "0Nm_BPFO_03", "0Nm_BPFO_10"]
    df = pd.concat(
        [extract_windows_dataframe(simulate_recording(cid, n_seconds=30, seed=20 + i)) for i, cid in enumerate(cids)],
        ignore_index=True,
    )
    splits = split_contiguous_blocks(df, gap_windows=2)
    modalities = ("vibration", "acoustic", "temperature", "current")
    recon = CrossModalReconstructor(modalities).fit(splits["train"]).calibrate(splits["cal"])
    clf = ModalityMaskedClassifier(modalities).fit(splits["train"])
    return splits, modalities, recon, clf


def test_classifier_under_outage_beats_mean_fill(decision_artifacts):
    splits, modalities, recon, clf = decision_artifacts
    train_df, test_df = splits["train"], splits["test"]
    mean_bl = MeanBaseline(modalities).fit(train_df)

    # Simulate vibration outage on test_df
    missing = ("vibration",)
    df_mean = mean_bl.predict_df(test_df, missing)
    df_recon = recon.predict_df(test_df, missing)

    y_true = test_df["fault_class"].to_numpy()
    y_pred_mean = clf.predict_df(df_mean, available_modalities=("acoustic", "temperature", "current"))
    y_pred_recon = clf.predict_df(df_recon, available_modalities=("acoustic", "temperature", "current"))

    f1_mean = f1_score(y_true, y_pred_mean, average="macro")
    f1_recon = f1_score(y_true, y_pred_recon, average="macro")
    assert f1_recon >= f1_mean, f"Recon F1 ({f1_recon:.3f}) < Mean fill F1 ({f1_mean:.3f})"


def test_repair_priority_ranks_by_uncertainty_reduction(decision_artifacts):
    _, modalities, recon, _ = decision_artifacts
    ranked = rank_repair_priority(("vibration", "acoustic"), recon, modalities)
    assert len(ranked) == 2
    assert ranked[0]["rank"] == 1
    assert ranked[0]["uncertainty_reduction"] >= ranked[1]["uncertainty_reduction"]


def test_recovery_probation_requires_n_consecutive_healthy_windows():
    tracker = RecoveryTracker(probation_windows=3)
    modalities = ("vibration", "acoustic", "temperature", "current")
    # Window 0: vibration fails
    s0 = tracker.update({"vibration": False, "acoustic": True, "temperature": True, "current": True})
    assert s0["vibration"] == "FAILED"
    # Windows 1, 2: vibration healthy -> still PROBATION
    s1 = tracker.update({"vibration": True, "acoustic": True, "temperature": True, "current": True})
    assert s1["vibration"] == "PROBATION"
    s2 = tracker.update({"vibration": True, "acoustic": True, "temperature": True, "current": True})
    assert s2["vibration"] == "PROBATION"
    # Window 3: 3rd consecutive healthy -> HEALTHY
    s3 = tracker.update({"vibration": True, "acoustic": True, "temperature": True, "current": True})
    assert s3["vibration"] == "HEALTHY"


def test_advice_and_trust_receipt_provenance(decision_artifacts):
    splits, modalities, recon, clf = decision_artifacts
    row = splits["test"].iloc[0]
    obs = {c: float(row[c]) for m in ("acoustic", "temperature", "current") for c in MODALITY_FEATURES[m]}
    inferred = recon.reconstruct_window(obs, ("vibration",))

    merged = dict(obs)
    for k, v in inferred.items():
        merged[k] = v.value
    pred, conf, _ = clf.predict_window(merged, available_modalities=("acoustic", "temperature", "current"))
    advice = advise_action(pred, conf, False, "Supported", ("acoustic", "temperature", "current"), modalities)
    assert advice["action"] in ("Continue", "Inspect", "Stop and check")
    assert advice["is_advice"] is True

    receipt = build_trust_receipt(
        window_idx=0,
        sensor_states={"vibration": "FAILED", "acoustic": "HEALTHY", "temperature": "HEALTHY", "current": "HEALTHY"},
        observed_features=obs,
        reconstructed_features=inferred,
        prediction=pred,
        confidence=conf,
        abstained=False,
        advice=advice,
        repair_priority=rank_repair_priority(("vibration",), recon, modalities),
    )
    assert receipt["provenance_check"]["inferred_tagged_observed"] == 0
    assert set(receipt["inferred"].keys()) == set(MODALITY_FEATURES["vibration"])
    for v in receipt["inferred"].values():
        assert v["tag"] == "INFERRED"
