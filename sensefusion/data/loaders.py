"""Loaders for KAIST rotating machine .mat and .tdms recordings."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import nptdms
import numpy as np
import scipy.io

TDMS_CHANNEL_MAP = {
    "temp_A": ("Log", "cDAQ9185-1F486B5Mod1/ai0"),
    "temp_B": ("Log", "cDAQ9185-1F486B5Mod1/ai1"),
    "current_U": ("Log", "cDAQ9185-1F486B5Mod2/ai0"),
    "current_V": ("Log", "cDAQ9185-1F486B5Mod2/ai2"),
    "current_W": ("Log", "cDAQ9185-1F486B5Mod2/ai3"),
}


def parse_condition_filename(filename: str) -> dict[str, Any]:
    """Parse a KAIST filename such as '2Nm_BPFI_03.mat' into condition metadata."""
    stem = Path(filename).stem
    parts = stem.split("_")
    load_nm = int(parts[0].replace("Nm", ""))
    fault_class = "Unbalance" if parts[1] == "Unbalalnce" else parts[1]
    severity = parts[2] if len(parts) > 2 else "none"
    return {
        "condition_id": stem.replace("Unbalalnce", "Unbalance"),
        "load_nm": load_nm,
        "fault_class": fault_class,
        "severity": severity,
    }


def load_mat_signal(path: Path) -> tuple[np.ndarray, float]:
    """Load LMS Test.Lab Signal struct from a .mat file -> (samples x channels, fs_hz)."""
    mat = scipy.io.loadmat(str(path))
    sig = mat["Signal"][0, 0]
    dt = float(sig["x_values"][0, 0]["increment"].flat[0])
    fs_hz = float(round(1.0 / dt))
    values = np.asarray(sig["y_values"][0, 0]["values"], dtype=np.float64)
    if values.ndim == 1:
        values = values[:, None]
    return values, fs_hz


def load_tdms_signals(path: Path) -> tuple[dict[str, np.ndarray], float]:
    """Load temperature and 3-phase current channels from a KAIST .tdms file."""
    tdms = nptdms.TdmsFile.read(str(path))
    log_group = tdms["Log"]
    channels: dict[str, np.ndarray] = {}
    fs_hz = 25600.0
    for key, (_, ch_name) in TDMS_CHANNEL_MAP.items():
        ch = log_group[ch_name]
        channels[key] = np.asarray(ch[:], dtype=np.float64)
        if key == "temp_A" and "wf_increment" in ch.properties:
            fs_hz = float(round(1.0 / float(ch.properties["wf_increment"])))
    return channels, fs_hz


def _slice_windows(arr: np.ndarray, fs_hz: int, n_seconds: int) -> np.ndarray:
    """Slice a (N, C) array into (n_seconds, fs_hz, C) non-overlapping 1s windows."""
    needed = n_seconds * fs_hz
    trimmed = arr[:needed]
    return trimmed.reshape(n_seconds, fs_hz, arr.shape[1])


def load_recording_windows(
    condition_id: str,
    raw_dir: Path,
    include_acoustic: bool = False,
    max_seconds: int | None = None,
) -> dict[str, Any]:
    """Load aligned 1-second windows for a KAIST condition across available modalities."""
    meta = parse_condition_filename(condition_id)
    vib_path = raw_dir / "vibration" / f"{condition_id}.mat"
    if not vib_path.exists():
        vib_path = raw_dir / "vibration" / f"{condition_id.replace('Unbalance', 'Unbalalnce')}.mat"
    tdms_path = raw_dir / "current_temp" / f"{condition_id}.tdms"
    if not tdms_path.exists():
        tdms_path = raw_dir / "current_temp" / f"{condition_id.replace('Unbalalnce', 'Unbalance')}.tdms"
    vib_arr, fs_vib = load_mat_signal(vib_path)
    tdms_ch, fs_tdms = load_tdms_signals(tdms_path)

    temp_arr = np.column_stack([tdms_ch["temp_A"], tdms_ch["temp_B"]])
    cur_channels = [tdms_ch[k] for k in ("current_U", "current_V", "current_W") if len(tdms_ch[k]) > 0]
    cur_arr = np.column_stack(cur_channels)

    fs_vib_i = int(round(fs_vib))
    fs_tdms_i = int(round(fs_tdms))
    avail_seconds = [len(vib_arr) // fs_vib_i, len(temp_arr) // fs_tdms_i]

    ac_arr: np.ndarray | None = None
    fs_ac_i = 51200
    if include_acoustic:
        ac_path = raw_dir / "acoustic" / f"{condition_id}.mat"
        if not ac_path.exists():
            raise FileNotFoundError(f"Acoustic file not available for {condition_id}: {ac_path}")
        ac_arr, fs_ac = load_mat_signal(ac_path)
        fs_ac_i = int(round(fs_ac))
        avail_seconds.append(len(ac_arr) // fs_ac_i)

    n_seconds = min(avail_seconds)
    if max_seconds is not None:
        n_seconds = min(n_seconds, max_seconds)

    return {
        "meta": meta,
        "fs": {
            "vibration": fs_vib_i,
            "temperature": fs_tdms_i,
            "current": fs_tdms_i,
            "acoustic": fs_ac_i if include_acoustic else None,
        },
        "vibration": _slice_windows(vib_arr, fs_vib_i, n_seconds),
        "temperature": _slice_windows(temp_arr, fs_tdms_i, n_seconds),
        "current": _slice_windows(cur_arr, fs_tdms_i, n_seconds),
        "acoustic": _slice_windows(ac_arr, fs_ac_i, n_seconds) if ac_arr is not None else None,
    }
