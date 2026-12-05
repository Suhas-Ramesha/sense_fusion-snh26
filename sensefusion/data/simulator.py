"""Seeded synthetic rotating-machine simulator matching the KAIST recording schema."""

from __future__ import annotations

from typing import Any

import numpy as np

from sensefusion.data.loaders import parse_condition_filename

# Class-specific physical signatures (amplitude, harmonic boost, impulse rate, temp offset)
_FAULT_PARAMS: dict[str, dict[str, float]] = {
    "Normal": {"vib_amp": 0.35, "impulse": 0.0, "ac_amp": 0.12, "cur_harm": 0.04, "temp_base": 25.5},
    "BPFI": {"vib_amp": 1.15, "impulse": 1.8, "ac_amp": 0.42, "cur_harm": 0.14, "temp_base": 28.0},
    "BPFO": {"vib_amp": 0.95, "impulse": 1.3, "ac_amp": 0.35, "cur_harm": 0.11, "temp_base": 27.2},
    "Misalign": {"vib_amp": 1.30, "impulse": 0.3, "ac_amp": 0.25, "cur_harm": 0.20, "temp_base": 29.0},
    "Unbalance": {"vib_amp": 1.50, "impulse": 0.1, "ac_amp": 0.22, "cur_harm": 0.17, "temp_base": 26.8},
}


def simulate_recording(
    condition_id: str,
    n_seconds: int = 60,
    seed: int = 42,
    include_acoustic: bool = True,
) -> dict[str, Any]:
    """Generate a seeded synthetic recording with the exact schema of load_recording_windows."""
    rng = np.random.default_rng(seed)
    meta = parse_condition_filename(condition_id)
    params = _FAULT_PARAMS.get(meta["fault_class"], _FAULT_PARAMS["Normal"])
    load_scale = 1.0 + 0.12 * meta["load_nm"]
    sev_scale = 1.25 if meta["severity"] in ("10", "30", "05", "3318mg") else 1.0

    fs_v = 25600
    fs_a = 51200
    t_v = np.arange(fs_v, dtype=np.float64) / fs_v
    t_a = np.arange(fs_a, dtype=np.float64) / fs_a

    vib = np.zeros((n_seconds, fs_v, 4), dtype=np.float64)
    temp = np.zeros((n_seconds, fs_v, 2), dtype=np.float64)
    cur = np.zeros((n_seconds, fs_v, 3), dtype=np.float64)
    ac = np.zeros((n_seconds, fs_a, 1), dtype=np.float64) if include_acoustic else None

    for w in range(n_seconds):
        # Vibration: 50 Hz shaft + harmonics + fault impulses + Gaussian noise
        base_vib = params["vib_amp"] * sev_scale * np.sin(2 * np.pi * 50.0 * t_v)
        hf_vib = 0.3 * params["vib_amp"] * sev_scale * np.sin(2 * np.pi * 1850.0 * t_v)
        impulses = np.zeros_like(t_v)
        if params["impulse"] > 0:
            idx = rng.integers(0, fs_v, size=int(18 * sev_scale))
            impulses[idx] = params["impulse"] * sev_scale * rng.normal(1.0, 0.2, size=len(idx))
        for ch in range(4):
            ch_gain = 1.0 + 0.05 * ch
            vib[w, :, ch] = ch_gain * (base_vib + hf_vib + impulses) + rng.normal(0.0, 0.08, size=fs_v)

        # Temperature: slow drift + small measurement noise
        drift = 0.015 * w
        temp[w, :, 0] = params["temp_base"] + 0.4 * meta["load_nm"] + drift + rng.normal(0.0, 0.03, size=fs_v)
        temp[w, :, 1] = params["temp_base"] + 0.2 + 0.4 * meta["load_nm"] + drift + rng.normal(0.0, 0.03, size=fs_v)

        # 3-phase motor current: 50 Hz + load amplitude + fault harmonic distortion
        amp = 2.2 * load_scale
        for ph, phase_shift in enumerate((0.0, 2 * np.pi / 3, 4 * np.pi / 3)):
            cur[w, :, ph] = (
                amp * np.sin(2 * np.pi * 50.0 * t_v + phase_shift)
                + amp * params["cur_harm"] * sev_scale * np.sin(2 * np.pi * 150.0 * t_v + phase_shift)
                + rng.normal(0.0, 0.04, size=fs_v)
            )

        if ac is not None:
            ac[w, :, 0] = (
                params["ac_amp"] * sev_scale * np.sin(2 * np.pi * 240.0 * t_a)
                + 0.25 * params["ac_amp"] * sev_scale * np.sin(2 * np.pi * 3200.0 * t_a)
                + rng.normal(0.0, 0.03, size=fs_a)
            )

    return {
        "meta": meta,
        "fs": {
            "vibration": fs_v,
            "temperature": fs_v,
            "current": fs_v,
            "acoustic": fs_a if include_acoustic else None,
        },
        "vibration": vib,
        "temperature": temp,
        "current": cur,
        "acoustic": ac,
    }
