"""Synthetic sensor fault injector for single and multi-sensor outages."""

from __future__ import annotations

import numpy as np

FAULT_TYPES: tuple[str, ...] = (
    "dropout",
    "flatline",
    "noise",
    "clipping",
    "drift",
    "packet_loss",
)


def inject_sensor_fault(
    window: np.ndarray,
    fault_type: str,
    seed: int = 0,
    severity: float = 1.0,
    step_idx: int = 0,
) -> np.ndarray:
    """Inject a named sensor fault into a 1-second (samples, channels) window."""
    if fault_type not in FAULT_TYPES:
        raise ValueError(f"Unknown fault_type '{fault_type}'. Expected one of {FAULT_TYPES}.")

    out = np.array(window, dtype=np.float64, copy=True)
    rng = np.random.default_rng(seed)
    n_samples, _ = out.shape

    if fault_type == "dropout":
        out[:] = 0.0
        return out

    if fault_type == "flatline":
        out[:] = out[0:1, :]
        return out

    if fault_type == "noise":
        col_std = np.maximum(np.std(out, axis=0), 0.25)
        noise = rng.normal(0.0, 6.0 * severity * col_std, size=out.shape)
        return out + noise

    if fault_type == "clipping":
        center = np.mean(out, axis=0, keepdims=True)
        span = np.maximum(np.max(np.abs(out - center), axis=0, keepdims=True), 1e-3)
        rail = 0.22 * span / max(severity, 0.25)
        return np.clip(out, center - rail, center + rail)

    if fault_type == "drift":
        col_scale = np.maximum(np.std(out, axis=0), 1.0)
        offset = severity * (1.0 + 0.2 * step_idx) * 8.0 * col_scale
        ramp = np.linspace(0.5, 1.5, n_samples)[:, None]
        return out + ramp * offset

    if fault_type == "packet_loss":
        chunk = max(64, n_samples // 40)
        n_drops = max(1, int(0.45 * severity * (n_samples // chunk)))
        starts = rng.choice(max(1, n_samples - chunk), size=min(n_drops, max(1, n_samples // chunk)), replace=False)
        for s in starts:
            out[s : s + chunk, :] = 0.0
        return out

    return out
