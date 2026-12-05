"""TDD tests for sensefusion.data (loaders, features, splits, simulator)."""

from pathlib import Path
import numpy as np
import pytest

from sensefusion.data.loaders import parse_condition_filename, load_recording_windows
from sensefusion.data.simulator import simulate_recording
from sensefusion.data.features import extract_windows_dataframe, MODALITY_FEATURES
from sensefusion.data.splits import (
    split_contiguous_blocks,
    leave_one_severity_out_splits,
    leave_one_load_out_splits,
)


def test_parse_condition_filename():
    assert parse_condition_filename("0Nm_Normal.mat") == {
        "condition_id": "0Nm_Normal",
        "load_nm": 0,
        "fault_class": "Normal",
        "severity": "none",
    }
    assert parse_condition_filename("2Nm_BPFI_03.mat") == {
        "condition_id": "2Nm_BPFI_03",
        "load_nm": 2,
        "fault_class": "BPFI",
        "severity": "03",
    }
    assert parse_condition_filename("4Nm_Unbalance_1169mg.tdms") == {
        "condition_id": "4Nm_Unbalance_1169mg",
        "load_nm": 4,
        "fault_class": "Unbalance",
        "severity": "1169mg",
    }


def test_simulate_recording_schema_and_determinism():
    r1 = simulate_recording("0Nm_Normal", n_seconds=10, seed=42, include_acoustic=True)
    r2 = simulate_recording("0Nm_Normal", n_seconds=10, seed=42, include_acoustic=True)
    assert r1["vibration"].shape == (10, 25600, 4)
    assert r1["temperature"].shape == (10, 25600, 2)
    assert r1["current"].shape == (10, 25600, 3)
    assert r1["acoustic"].shape == (10, 51200, 1)
    np.testing.assert_allclose(r1["vibration"], r2["vibration"])

    r_fault = simulate_recording("0Nm_BPFI_10", n_seconds=10, seed=42, include_acoustic=True)
    assert np.std(r_fault["vibration"]) > np.std(r1["vibration"])


def test_extract_windows_dataframe_columns_and_no_nans():
    rec = simulate_recording("0Nm_BPFO_03", n_seconds=8, seed=7, include_acoustic=True)
    df = extract_windows_dataframe(rec)
    assert len(df) == 8
    for mod, cols in MODALITY_FEATURES.items():
        for c in cols:
            assert c in df.columns
    assert not df.isna().any().any()
    assert (df["fault_class"] == "BPFO").all()


def test_split_contiguous_blocks_enforces_gap_and_order():
    recs = [
        simulate_recording("0Nm_Normal", n_seconds=40, seed=1, include_acoustic=True),
        simulate_recording("0Nm_BPFI_03", n_seconds=40, seed=2, include_acoustic=True),
    ]
    import pandas as pd
    df = pd.concat([extract_windows_dataframe(r) for r in recs], ignore_index=True)
    splits = split_contiguous_blocks(df, gap_windows=2)
    assert set(splits.keys()) == {"train", "cal", "val", "test"}
    for name, part in splits.items():
        assert len(part) > 0, f"{name} split is empty"

    for cid in df["condition_id"].unique():
        tr = splits["train"].query("condition_id == @cid")["window_idx"]
        ca = splits["cal"].query("condition_id == @cid")["window_idx"]
        va = splits["val"].query("condition_id == @cid")["window_idx"]
        te = splits["test"].query("condition_id == @cid")["window_idx"]
        assert tr.max() + 2 < ca.min()
        assert ca.max() + 2 < va.min()
        assert va.max() + 2 < te.min()


def test_split_contiguous_blocks_minimum_length_case():
    import pandas as pd
    df = extract_windows_dataframe(simulate_recording("0Nm_Normal", n_seconds=10, seed=5))
    splits = split_contiguous_blocks(df, gap_windows=2)
    for name, part in splits.items():
        assert len(part) == 1, f"Expected 1 window in {name}, got {len(part)}"


def test_cross_condition_holdouts():
    import pandas as pd
    df_a = pd.concat([
        extract_windows_dataframe(simulate_recording("0Nm_Normal", 10, seed=1)),
        extract_windows_dataframe(simulate_recording("0Nm_BPFI_03", 10, seed=2)),
        extract_windows_dataframe(simulate_recording("0Nm_BPFI_10", 10, seed=3)),
    ], ignore_index=True)
    tr_a, te_a = leave_one_severity_out_splits(df_a, holdout_severity="10")
    assert "10" not in tr_a["severity"].values
    assert set(te_a["severity"].unique()) == {"10"}

    df_b = pd.concat([
        extract_windows_dataframe(simulate_recording("0Nm_Normal", 10, seed=1, include_acoustic=False)),
        extract_windows_dataframe(simulate_recording("2Nm_Normal", 10, seed=2, include_acoustic=False)),
        extract_windows_dataframe(simulate_recording("4Nm_Normal", 10, seed=3, include_acoustic=False)),
    ], ignore_index=True)
    tr_b, te_b = leave_one_load_out_splits(df_b, holdout_load_nm=4)
    assert 4 not in tr_b["load_nm"].values
    assert set(te_b["load_nm"].unique()) == {4}


@pytest.mark.skipif(not Path("data/raw/vibration/0Nm_Normal.mat").exists(), reason="Raw KAIST data not present")
def test_load_real_kaist_recording_smoke():
    rec = load_recording_windows("0Nm_Normal", Path("data/raw"), include_acoustic=True, max_seconds=5)
    assert rec["vibration"].shape == (5, 25600, 4)
    assert rec["acoustic"].shape == (5, 51200, 1)
    assert rec["temperature"].shape[0] == 5
    assert rec["current"].shape[0] == 5
    df = extract_windows_dataframe(rec)
    assert len(df) == 5
    assert not df.isna().any().any()
