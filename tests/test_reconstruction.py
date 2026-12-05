"""TDD tests for cross-modal reconstruction, split conformal intervals, and abstention."""

import numpy as np
import pandas as pd
import pytest

from sensefusion.data.simulator import simulate_recording
from sensefusion.data.features import extract_windows_dataframe, MODALITY_FEATURES
from sensefusion.data.splits import split_contiguous_blocks
from sensefusion.models.reconstructor import (
    MeanBaseline,
    KNNBaseline,
    CrossModalReconstructor,
)
from sensefusion.models.abstention import AbstentionPolicy


@pytest.fixture(scope="module")
def sim_artifacts():
    cids = ["0Nm_Normal", "0Nm_BPFI_03", "0Nm_BPFI_10", "0Nm_BPFO_03", "0Nm_BPFO_10"]
    df = pd.concat(
        [extract_windows_dataframe(simulate_recording(cid, n_seconds=30, seed=10 + i)) for i, cid in enumerate(cids)],
        ignore_index=True,
    )
    splits = split_contiguous_blocks(df, gap_windows=2)
    modalities = ("vibration", "acoustic", "temperature", "current")
    recon = CrossModalReconstructor(modalities).fit(splits["train"]).calibrate(splits["cal"])
    return splits, modalities, recon


def test_reconstructor_beats_baselines_on_most_single_sensor_outages(sim_artifacts):
    splits, modalities, recon = sim_artifacts
    train_df, test_df = splits["train"], splits["test"]

    mean_bl = MeanBaseline(modalities).fit(train_df)
    knn_bl = KNNBaseline(modalities).fit(train_df)

    beats = 0
    for missing_mod in modalities:
        cols = MODALITY_FEATURES[missing_mod]
        stds = np.maximum(train_df[cols].std().to_numpy(), 1e-6)
        y_true = test_df[cols].to_numpy()
        pred_mean = mean_bl.predict_df(test_df, (missing_mod,))[cols].to_numpy()
        pred_knn = knn_bl.predict_df(test_df, (missing_mod,))[cols].to_numpy()
        pred_recon = recon.predict_df(test_df, (missing_mod,))[cols].to_numpy()

        nmae_best_bl = min(
            float(np.mean(np.abs(y_true - pred_mean) / stds)),
            float(np.mean(np.abs(y_true - pred_knn) / stds)),
        )
        nmae_recon = float(np.mean(np.abs(y_true - pred_recon) / stds))
        if nmae_recon <= nmae_best_bl * 1.02:
            beats += 1

    assert beats >= 3, f"Reconstructor beat best baseline on only {beats}/4 single-sensor outages"


def test_conformal_90_interval_coverage_and_provenance(sim_artifacts):
    splits, modalities, recon = sim_artifacts
    test_df = splits["test"]

    coverages = []
    for missing_mod in modalities:
        cols = MODALITY_FEATURES[missing_mod]
        for _, row in test_df.iterrows():
            obs = {c: float(row[c]) for m in modalities if m != missing_mod for c in MODALITY_FEATURES[m]}
            res = recon.reconstruct_window(obs, (missing_mod,))
            for c in cols:
                r = res[c]
                assert r.tag == "INFERRED", "Reconstructed value must NEVER be tagged OBSERVED"
                coverages.append(float(r.lower <= row[c] <= r.upper))

    cov = float(np.mean(coverages))
    assert 0.80 <= cov <= 0.99, f"Conformal coverage out of bounds: {cov:.3f}"


def test_abstention_triggers_when_too_few_sensors_remain(sim_artifacts):
    splits, modalities, recon = sim_artifacts
    policy = AbstentionPolicy(min_healthy_modalities=2).fit(recon, splits["cal"])

    abstain_0, reason_0 = policy.should_abstain(healthy_modalities=(), reliability_scores={m: 0.0 for m in modalities})
    assert abstain_0 and "insufficient" in reason_0.lower()

    abstain_1, _ = policy.should_abstain(healthy_modalities=("temperature",), reliability_scores={"temperature": 0.9})
    assert abstain_1

    abstain_3, _ = policy.should_abstain(
        healthy_modalities=("vibration", "temperature", "current"),
        reliability_scores={"vibration": 0.95, "temperature": 0.95, "current": 0.95},
    )
    assert not abstain_3
