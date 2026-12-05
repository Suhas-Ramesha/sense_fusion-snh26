"""Sensor health monitor and reliability scorer."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np


@dataclass(frozen=True)
class SensorHealthReport:
    """Per-window health assessment for a single sensor modality."""

    modality: str
    status: str  # "HEALTHY", "DEGRADED", "FAILED"
    reliability: float  # [0.0, 1.0]
    is_sensor_fault: bool
    fault_reason: str | None = None


class SensorHealthMonitor:
    """Monitors per-modality signal integrity without confusing machine faults with sensor faults."""

    def __init__(self) -> None:
        self._baselines: dict[str, dict[str, float]] = {}

    def fit(self, windows_by_modality: dict[str, np.ndarray]) -> "SensorHealthMonitor":
        """Calibrate healthy-sensor envelopes from clean training windows (Normal + machine faults)."""
        self._baselines = {}
        for mod, arr in windows_by_modality.items():
            if arr is None or len(arr) == 0:
                continue
            # arr shape: (N_windows, samples, channels)
            means = np.mean(arr, axis=1)  # (N, C)
            stds = np.std(arr, axis=1)    # (N, C)
            diff_stds = np.std(np.diff(arr, axis=1), axis=1)  # (N, C)

            self._baselines[mod] = {
                "min_mean": np.min(means, axis=0),
                "max_mean": np.max(means, axis=0),
                "min_std": float(np.min(stds)),
                "max_std": float(np.max(stds)),
                "max_diff_std": float(np.max(diff_stds)),
                "mean_span": np.maximum(
                    np.max(means, axis=0) - np.min(means, axis=0),
                    1.0 if mod == "temperature" else 0.5 * np.max(stds, axis=0),
                ),
            }
        return self

    @staticmethod
    def _has_contiguous_zero_run(window: np.ndarray, min_run: int = 32) -> bool:
        """Return True if any channel contains >= min_run consecutive exact zeros."""
        for c in range(window.shape[1]):
            is_zero = window[:, c] == 0.0
            if not np.any(is_zero):
                continue
            padded = np.concatenate(([False], is_zero, [False]))
            edges = np.diff(padded.astype(np.int8))
            starts = np.flatnonzero(edges == 1)
            ends = np.flatnonzero(edges == -1)
            if len(starts) > 0 and int(np.max(ends - starts)) >= min_run:
                return True
        return False

    def assess_window(self, window: np.ndarray, modality: str) -> SensorHealthReport:
        """Assess a single (samples, channels) 1-second window for sensor faults."""
        if modality not in self._baselines:
            raise ValueError(f"Monitor not fitted for modality '{modality}'")

        base = self._baselines[modality]
        if not np.all(np.isfinite(window)):
            return SensorHealthReport(modality, "FAILED", 0.0, True, "nan_or_inf")

        rms = float(np.sqrt(np.mean(window**2)))
        if rms < 1e-6 or (modality == "temperature" and float(np.mean(window)) < 1.0):
            return SensorHealthReport(modality, "FAILED", 0.0, True, "dropout")

        # Flatline: any channel has near-zero sample-to-sample variation
        diffs = np.abs(np.diff(window, axis=0))
        if float(np.min(np.max(diffs, axis=0))) < 1e-9:
            return SensorHealthReport(modality, "FAILED", 0.0, True, "flatline")

        # Packet loss: contiguous zero runs (>= 32 samples) or >15% exact-zero samples
        zero_frac = float(np.mean(window == 0.0))
        if zero_frac > 0.15 or self._has_contiguous_zero_run(window, min_run=32):
            return SensorHealthReport(modality, "FAILED", 0.1, True, "packet_loss")

        # Clipping: >10% of samples pinned at exact min or max rail per channel
        for c in range(window.shape[1]):
            col = window[:, c]
            cmin, cmax = float(np.min(col)), float(np.max(col))
            if cmax - cmin > 1e-9:
                rail_frac = float(np.mean((col == cmin) | (col == cmax)))
                if rail_frac > 0.10:
                    return SensorHealthReport(modality, "FAILED", 0.15, True, "clipping")

        # Excessive broadband noise
        diff_std = float(np.max(np.std(np.diff(window, axis=0), axis=0)))
        if diff_std > 3.5 * max(base["max_diff_std"], 1e-6):
            ratio = diff_std / max(base["max_diff_std"], 1e-6)
            rel = float(np.clip(1.0 / ratio, 0.05, 0.45))
            return SensorHealthReport(modality, "DEGRADED", rel, True, "noise")

        # Sensor drift: per-channel DC offset far outside observed healthy-sensor envelope
        ch_means = np.mean(window, axis=0)
        margins = 3.0 * base["mean_span"]
        if np.any((ch_means < base["min_mean"] - margins) | (ch_means > base["max_mean"] + margins)):
            return SensorHealthReport(modality, "DEGRADED", 0.25, True, "drift")

        # Healthy sensor: compute smooth reliability score in [0.75, 1.0]
        noise_ratio = diff_std / max(base["max_diff_std"], 1e-6)
        reliability = float(np.clip(1.0 - 0.1 * max(0.0, noise_ratio - 1.0), 0.75, 1.0))
        return SensorHealthReport(modality, "HEALTHY", reliability, False, None)
