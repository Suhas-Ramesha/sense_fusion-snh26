"""Window-level feature extraction for vibration, acoustic, temperature, and current."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import kurtosis

MODALITY_FEATURES: dict[str, list[str]] = {
    "vibration": [
        "vib_rms",
        "vib_peak",
        "vib_kurtosis",
        "vib_crest",
        "vib_spec_centroid",
        "vib_hf_energy",
        "vib_ch_imbalance",
    ],
    "acoustic": [
        "ac_rms",
        "ac_peak",
        "ac_kurtosis",
        "ac_crest",
        "ac_spec_centroid",
        "ac_hf_energy",
    ],
    "temperature": [
        "temp_mean_A",
        "temp_mean_B",
        "temp_diff",
        "temp_slope",
    ],
    "current": [
        "cur_rms_mean",
        "cur_thd_proxy",
        "cur_phase_imbalance",
        "cur_crest",
        "cur_kurtosis",
    ],
}


def _spectral_stats(sig: np.ndarray, fs_hz: float) -> tuple[float, float]:
    """Return (spectral_centroid_hz, high_freq_energy_ratio) from 1D or 2D (samples, ch) signal."""
    arr = sig[:, None] if sig.ndim == 1 else sig
    centered = arr - np.mean(arr, axis=0, keepdims=True)
    power = np.mean(np.abs(np.fft.rfft(centered, axis=0)) ** 2, axis=1)
    total = float(np.sum(power)) + 1e-12
    freqs = np.fft.rfftfreq(arr.shape[0], d=1.0 / fs_hz)
    centroid = float(np.sum(freqs * power) / total)
    hf_mask = freqs >= 1000.0
    hf_ratio = float(np.sum(power[hf_mask]) / total)
    return centroid, hf_ratio


def extract_modality_features(window: np.ndarray, modality: str, fs_hz: float) -> dict[str, float]:
    """Extract compact physical features from a single 1-second (samples, channels) window."""
    if modality == "vibration":
        ch_rms = np.sqrt(np.mean(window**2, axis=0))
        rms = float(np.mean(ch_rms))
        peak = float(np.max(np.abs(window)))
        kurt = float(np.mean([kurtosis(window[:, c], fisher=False) for c in range(window.shape[1])]))
        crest = float(peak / (rms + 1e-9))
        centroid, hf_ratio = _spectral_stats(window, fs_hz)
        imbalance = float(np.max(ch_rms) / (np.min(ch_rms) + 1e-9))
        return {
            "vib_rms": rms,
            "vib_peak": peak,
            "vib_kurtosis": kurt,
            "vib_crest": crest,
            "vib_spec_centroid": centroid,
            "vib_hf_energy": hf_ratio,
            "vib_ch_imbalance": imbalance,
        }

    if modality == "acoustic":
        sig = window[:, 0]
        rms = float(np.sqrt(np.mean(sig**2)))
        peak = float(np.max(np.abs(sig)))
        kurt = float(kurtosis(sig, fisher=False))
        crest = float(peak / (rms + 1e-9))
        centroid, hf_ratio = _spectral_stats(sig, fs_hz)
        return {
            "ac_rms": rms,
            "ac_peak": peak,
            "ac_kurtosis": kurt,
            "ac_crest": crest,
            "ac_spec_centroid": centroid,
            "ac_hf_energy": hf_ratio,
        }

    if modality == "temperature":
        mean_a = float(np.mean(window[:, 0]))
        mean_b = float(np.mean(window[:, 1]))
        diff = float(mean_b - mean_a)
        n = window.shape[0]
        half = n // 2
        slope = float(np.mean(window[half:, 0]) - np.mean(window[:half, 0]))
        return {
            "temp_mean_A": mean_a,
            "temp_mean_B": mean_b,
            "temp_diff": diff,
            "temp_slope": slope,
        }

    if modality == "current":
        ch_rms = np.sqrt(np.mean(window**2, axis=0))
        rms_mean = float(np.mean(ch_rms))
        imbalance = float((np.max(ch_rms) - np.min(ch_rms)) / (rms_mean + 1e-9))
        peak = float(np.max(np.abs(window)))
        crest = float(peak / (rms_mean + 1e-9))
        kurt = float(np.mean([kurtosis(window[:, c], fisher=False) for c in range(window.shape[1])]))
        # THD proxy: ratio of energy above 75 Hz to total energy
        sig = window[:, 0] - np.mean(window[:, 0])
        power = np.abs(np.fft.rfft(sig)) ** 2
        freqs = np.fft.rfftfreq(len(sig), d=1.0 / fs_hz)
        thd_proxy = float(np.sum(power[freqs > 75.0]) / (np.sum(power) + 1e-12))
        return {
            "cur_rms_mean": rms_mean,
            "cur_thd_proxy": thd_proxy,
            "cur_phase_imbalance": imbalance,
            "cur_crest": crest,
            "cur_kurtosis": kurt,
        }

    raise ValueError(f"Unknown modality: {modality}")


def extract_windows_dataframe(recording: dict[str, Any]) -> pd.DataFrame:
    """Convert an aligned recording dict into a tidy per-window feature DataFrame."""
    meta = recording["meta"]
    fs = recording["fs"]
    n_windows = recording["vibration"].shape[0]
    has_acoustic = recording.get("acoustic") is not None

    rows: list[dict[str, Any]] = []
    for idx in range(n_windows):
        row: dict[str, Any] = {
            "condition_id": meta["condition_id"],
            "load_nm": meta["load_nm"],
            "fault_class": meta["fault_class"],
            "severity": meta["severity"],
            "window_idx": idx,
        }
        for mod in ("vibration", "temperature", "current"):
            row.update(extract_modality_features(recording[mod][idx], mod, float(fs[mod])))
        if has_acoustic:
            row.update(extract_modality_features(recording["acoustic"][idx], "acoustic", float(fs["acoustic"])))
        rows.append(row)

    return pd.DataFrame(rows)
