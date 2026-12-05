"""Leakage-safe contiguous time-block splitting and cross-condition holdouts."""

from __future__ import annotations

import pandas as pd


def split_contiguous_blocks(
    df: pd.DataFrame,
    train_frac: float = 0.55,
    cal_frac: float = 0.20,
    val_frac: float = 0.10,
    test_frac: float = 0.15,
    gap_windows: int = 2,
) -> dict[str, pd.DataFrame]:
    """Split each recording into contiguous [train | gap | cal | gap | val | gap | test] blocks.

    Guard gaps (>= gap_windows) are dropped at every split boundary so adjacent windows
    never leak across splits.
    """
    if abs((train_frac + cal_frac + val_frac + test_frac) - 1.0) > 1e-6:
        raise ValueError("Split fractions must sum to 1.0")
    if gap_windows < 1:
        raise ValueError("gap_windows must be >= 1 to prevent boundary leakage")

    buckets: dict[str, list[pd.DataFrame]] = {"train": [], "cal": [], "val": [], "test": []}

    for _, group in df.groupby("condition_id", sort=True):
        g = group.sort_values("window_idx").reset_index(drop=True)
        n = len(g)
        total_gaps = 3 * gap_windows
        usable = n - total_gaps
        if usable < 4:
            raise ValueError(f"Recording too short ({n} windows) for 4 splits with gap={gap_windows}")

        rem = usable - 4
        n_train = 1 + int(rem * train_frac)
        n_cal = 1 + int(rem * cal_frac)
        n_val = 1 + int(rem * val_frac)
        n_test = usable - n_train - n_cal - n_val

        i0 = 0
        i1 = i0 + n_train
        j0 = i1 + gap_windows
        j1 = j0 + n_cal
        k0 = j1 + gap_windows
        k1 = k0 + n_val
        m0 = k1 + gap_windows
        m1 = m0 + n_test

        buckets["train"].append(g.iloc[i0:i1])
        buckets["cal"].append(g.iloc[j0:j1])
        buckets["val"].append(g.iloc[k0:k1])
        buckets["test"].append(g.iloc[m0:m1])

    return {k: pd.concat(v, ignore_index=True) for k, v in buckets.items()}


def leave_one_severity_out_splits(
    df_exp_a: pd.DataFrame,
    holdout_severity: str,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Hold out one fault severity on Experiment A (keeping Normal in train or both)."""
    test_df = df_exp_a[df_exp_a["severity"] == holdout_severity].reset_index(drop=True)
    train_df = df_exp_a[df_exp_a["severity"] != holdout_severity].reset_index(drop=True)
    return train_df, test_df


def leave_one_load_out_splits(
    df_exp_b: pd.DataFrame,
    holdout_load_nm: int,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Hold out one torque load (e.g. 4 Nm) on Experiment B."""
    test_df = df_exp_b[df_exp_b["load_nm"] == holdout_load_nm].reset_index(drop=True)
    train_df = df_exp_b[df_exp_b["load_nm"] != holdout_load_nm].reset_index(drop=True)
    return train_df, test_df
