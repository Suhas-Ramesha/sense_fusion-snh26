"""FastAPI backend serving SenseFusion real KAIST Exp A & Exp B models + React UI."""

from __future__ import annotations

import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import f1_score

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sensefusion.data.features import MODALITY_FEATURES, extract_windows_dataframe
from sensefusion.data.simulator import simulate_recording
from sensefusion.data.splits import leave_one_load_out_splits, split_contiguous_blocks
from sensefusion.decision.engine import (
    RecoveryTracker,
    advise_action,
    build_trust_receipt,
    rank_repair_priority,
)
from sensefusion.faults.health import SensorHealthMonitor
from sensefusion.faults.injector import inject_sensor_fault
from sensefusion.models.abstention import AbstentionPolicy
from sensefusion.models.classifier import ModalityMaskedClassifier
from sensefusion.models.reconstructor import (
    CrossModalReconstructor,
    MeanBaseline,
    ReconstructedFeature,
)

PRIMARY_FEATURE: dict[str, str] = {
    "vibration": "vib_rms",
    "acoustic": "ac_rms",
    "temperature": "temp_mean_A",
    "current": "cur_rms_mean",
    "air_temp": "Air temperature [K]",
    "proc_temp": "Process temperature [K]",
    "speed": "Rotational speed [rpm]",
    "torque": "Torque [Nm]",
}

MODALITY_META: dict[str, dict[str, str]] = {
    "vibration": {"label": "Vibration", "spec": "25.6 kHz · 4-ch", "unit": "g"},
    "acoustic": {"label": "Acoustic", "spec": "51.2 kHz · 1-ch", "unit": "Pa"},
    "temperature": {"label": "Temperature", "spec": "25.6 kHz · 2-ch", "unit": "°C"},
    "current": {"label": "Motor Current", "spec": "25.6 kHz · 3-ph", "unit": "A"},
    "air_temp": {"label": "Air Temp", "spec": "Ambient · 1 Hz", "unit": "K"},
    "proc_temp": {"label": "Process Temp", "spec": "Spindle · 1 Hz", "unit": "K"},
    "speed": {"label": "Rotational Speed", "spec": "Encoder · 1 Hz", "unit": "rpm"},
    "torque": {"label": "Shaft Torque", "spec": "Load Cell · 1 Hz", "unit": "Nm"},
}

MODALITY_FEATURES.update({
    "air_temp": ["Air temperature [K]"],
    "proc_temp": ["Process temperature [K]"],
    "speed": ["Rotational speed [rpm]"],
    "torque": ["Torque [Nm]"],
})


def _build_experiment_c() -> dict[str, Any]:
    from sklearn.model_selection import train_test_split

    modalities = ("air_temp", "proc_temp", "speed", "torque")
    csv_path = ROOT / "data/external/ai4i2020.csv"
    df = pd.read_csv(csv_path)

    def _label(row: pd.Series) -> str:
        for c in ("HDF", "PWF", "OSF", "TWF"):
            if int(row[c]) == 1:
                return c
        return "Normal"

    df["fault_class"] = df.apply(_label, axis=1)
    df["condition_id"] = df["fault_class"]
    df["window_idx"] = np.arange(len(df))

    train_df, rest_df = train_test_split(df, test_size=0.45, stratify=df["fault_class"], random_state=42)
    cal_df, test_df = train_test_split(rest_df, test_size=0.55, stratify=rest_df["fault_class"], random_state=42)
    # Cap train_df at 2500 stratified rows for fast startup while preserving all failure classes
    if len(train_df) > 2500:
        train_df, _ = train_test_split(train_df, train_size=2500, stratify=train_df["fault_class"], random_state=42)

    recon = CrossModalReconstructor(modalities).fit(train_df).calibrate(cal_df)
    mean_bl = MeanBaseline(modalities).fit(train_df)
    clf = ModalityMaskedClassifier(modalities).fit(train_df)
    abstainer = AbstentionPolicy(min_healthy_modalities=2).fit(recon, cal_df)

    # Probe waveforms for oscilloscope & SensorHealthMonitor
    rng = np.random.default_rng(42)
    t = np.linspace(0, 1, 256)
    probe_bank = {
        "air_temp": (298.0 + 0.05 * np.sin(2 * np.pi * t) + rng.normal(0, 0.02, (8, 256, 1))),
        "proc_temp": (308.5 + 0.06 * np.sin(2 * np.pi * t) + rng.normal(0, 0.02, (8, 256, 1))),
        "speed": (1500.0 + 18.0 * np.sin(2 * np.pi * 6 * t) + rng.normal(0, 2.0, (8, 256, 1))),
        "torque": (40.0 + 2.5 * np.sin(2 * np.pi * 4 * t) + rng.normal(0, 0.3, (8, 256, 1))),
    }
    health_monitor = SensorHealthMonitor().fit({m: probe_bank[m][:5] for m in modalities})
    probe_windows = {m: probe_bank[m][5] for m in modalities}

    proof_rows = []
    cov_all: list[float] = []
    sample_test = test_df.iloc[:: max(1, len(test_df) // 80)]
    for mod in modalities:
        cols = MODALITY_FEATURES[mod]
        std = max(float(train_df[cols[0]].std()), 1e-6)
        yt = test_df[cols].to_numpy()
        pm = mean_bl.predict_df(test_df, (mod,))[cols].to_numpy()
        pr = recon.predict_df(test_df, (mod,))[cols].to_numpy()
        nmae_mean = float(np.mean(np.abs(yt - pm) / std))
        nmae_recon = float(np.mean(np.abs(yt - pr) / std))

        mod_cov = []
        for _, row in sample_test.iterrows():
            obs = {c: float(row[c]) for m in modalities if m != mod for c in MODALITY_FEATURES[m]}
            res = recon.reconstruct_window(obs, (mod,))
            mod_cov.append(float(res[cols[0]].lower <= row[cols[0]] <= res[cols[0]].upper))
        cov_m = float(np.mean(mod_cov))
        cov_all.extend(mod_cov)

        y_true = test_df["fault_class"].to_numpy()
        avail = [m for m in modalities if m != mod]
        f1_mean = float(f1_score(y_true, clf.predict_df(mean_bl.predict_df(test_df, (mod,)), avail), average="macro"))
        f1_recon = float(f1_score(y_true, clf.predict_df(recon.predict_df(test_df, (mod,)), avail), average="macro"))
        proof_rows.append({
            "modality": mod,
            "mean_nmae": round(nmae_mean, 3),
            "recon_nmae": round(nmae_recon, 3),
            "coverage_90": round(cov_m, 3),
            "mean_fill_f1": round(f1_mean, 3),
            "recon_f1": round(f1_recon, 3),
        })

    temp_clf = HistGradientBoostingClassifier(max_iter=40, random_state=42).fit(
        train_df[MODALITY_FEATURES["air_temp"]], train_df["fault_class"]
    )
    temp_f1 = float(f1_score(test_df["fault_class"], temp_clf.predict(test_df[MODALITY_FEATURES["air_temp"]]), average="macro"))
    all_f1 = float(f1_score(test_df["fault_class"], clf.predict_df(test_df, modalities), average="macro"))

    cids = ["Normal", "HDF", "PWF", "OSF", "TWF"]
    test_by_cid = {
        cid: grp.reset_index(drop=True)
        for cid, grp in test_df.groupby("condition_id")
    }

    return {
        "id": "C",
        "title": "Exp C · UCI AI4I 2020 · 4 Sensors (10,000 Cycles)",
        "modalities": modalities,
        "cids": [c for c in cids if c in test_by_cid],
        "total_windows": int(len(df)),
        "test_by_cid": test_by_cid,
        "recon": recon,
        "clf": clf,
        "abstainer": abstainer,
        "health_monitor": health_monitor,
        "probe_windows": probe_windows,
        "proof": {
            "rows": proof_rows,
            "overall_coverage": round(float(np.mean(cov_all)), 3),
            "all_sensors_f1": round(all_f1, 3),
            "temp_only_f1": round(temp_f1, 3),
            "extra_metric": {"label": "Dataset", "value_text": "UCI AI4I 2020 (External)"},
        },
    }


def _build_experiment(exp_id: str) -> dict[str, Any]:
    if exp_id == "A":
        modalities = ("vibration", "acoustic", "temperature", "current")
        csv_path = ROOT / "data/sample/kaist_exp_a_sample.csv"
        title = "Exp A · 0 Nm · 4 Modalities (5 Recordings)"
        include_ac = True
    else:
        modalities = ("vibration", "temperature", "current")
        csv_path = ROOT / "data/sample/kaist_exp_b_sample.csv"
        title = "Exp B · 0/2/4 Nm · 3 Modalities (45 Recordings)"
        include_ac = False

    if not csv_path.exists():
        cids = ["0Nm_Normal", "0Nm_BPFI_03", "0Nm_BPFO_03"]
        df = pd.concat(
            [extract_windows_dataframe(simulate_recording(c, 20, seed=i, include_acoustic=include_ac)) for i, c in enumerate(cids)],
            ignore_index=True,
        )
    else:
        df = pd.read_csv(csv_path)

    splits = split_contiguous_blocks(df, gap_windows=2)
    train_df, cal_df, test_df = splits["train"], splits["cal"], splits["test"]

    recon = CrossModalReconstructor(modalities).fit(train_df).calibrate(cal_df)
    mean_bl = MeanBaseline(modalities).fit(train_df)
    clf = ModalityMaskedClassifier(modalities).fit(train_df)
    abstainer = AbstentionPolicy(min_healthy_modalities=2).fit(recon, cal_df)

    probe_rec = simulate_recording("0Nm_Normal", n_seconds=8, seed=42, include_acoustic=include_ac)
    health_monitor = SensorHealthMonitor().fit({m: probe_rec[m][:5] for m in modalities})
    probe_windows = {m: probe_rec[m][5] for m in modalities}

    # Proof metrics
    proof_rows = []
    cov_all: list[float] = []
    for mod in modalities:
        cols = MODALITY_FEATURES[mod]
        stds = np.maximum(train_df[cols].std().to_numpy(), 1e-6)
        yt = test_df[cols].to_numpy()
        pm = mean_bl.predict_df(test_df, (mod,))[cols].to_numpy()
        pr = recon.predict_df(test_df, (mod,))[cols].to_numpy()
        nmae_mean = float(np.mean(np.abs(yt - pm) / stds))
        nmae_recon = float(np.mean(np.abs(yt - pr) / stds))

        sample_test = test_df.iloc[:: max(1, len(test_df) // 60)]
        mod_cov = []
        for _, row in sample_test.iterrows():
            obs = {c: float(row[c]) for m in modalities if m != mod for c in MODALITY_FEATURES[m]}
            res = recon.reconstruct_window(obs, (mod,))
            for c in cols:
                mod_cov.append(float(res[c].lower <= row[c] <= res[c].upper))
        cov_m = float(np.mean(mod_cov))
        cov_all.extend(mod_cov)

        y_true = test_df["fault_class"].to_numpy()
        avail = [m for m in modalities if m != mod]
        f1_mean = float(f1_score(y_true, clf.predict_df(mean_bl.predict_df(test_df, (mod,)), avail), average="macro"))
        f1_recon = float(f1_score(y_true, clf.predict_df(recon.predict_df(test_df, (mod,)), avail), average="macro"))
        proof_rows.append({
            "modality": mod,
            "mean_nmae": round(nmae_mean, 3),
            "recon_nmae": round(nmae_recon, 3),
            "coverage_90": round(cov_m, 3),
            "mean_fill_f1": round(f1_mean, 3),
            "recon_f1": round(f1_recon, 3),
        })

    temp_clf = HistGradientBoostingClassifier(max_iter=40, random_state=42).fit(
        train_df[MODALITY_FEATURES["temperature"]], train_df["fault_class"]
    )
    temp_f1 = float(f1_score(test_df["fault_class"], temp_clf.predict(test_df[MODALITY_FEATURES["temperature"]]), average="macro"))
    all_f1 = float(f1_score(test_df["fault_class"], clf.predict_df(test_df, modalities), average="macro"))

    extra_metric = None
    if exp_id == "B" and 4 in df["load_nm"].values:
        tr_l, te_l = leave_one_load_out_splits(df, 4)
        clf_l = ModalityMaskedClassifier(modalities).fit(tr_l)
        extra_metric = {
            "label": "Leave-One-Load-Out F1 (4 Nm)",
            "value": round(float(f1_score(te_l["fault_class"], clf_l.predict_df(te_l, modalities), average="macro")), 3),
        }

    raw_cids = sorted(df["condition_id"].unique().tolist())
    cids = (["0Nm_Normal"] + [c for c in raw_cids if c != "0Nm_Normal"]) if "0Nm_Normal" in raw_cids else raw_cids

    # Group test_df rows by condition_id for instant replay
    test_by_cid = {
        cid: grp.sort_values("window_idx").reset_index(drop=True)
        for cid, grp in test_df.groupby("condition_id")
    }

    return {
        "id": exp_id,
        "title": title,
        "modalities": modalities,
        "cids": cids,
        "total_windows": int(len(df)),
        "test_by_cid": test_by_cid,
        "recon": recon,
        "clf": clf,
        "abstainer": abstainer,
        "health_monitor": health_monitor,
        "probe_windows": probe_windows,
        "proof": {
            "rows": proof_rows,
            "overall_coverage": round(float(np.mean(cov_all)), 3),
            "all_sensors_f1": round(all_f1, 3),
            "temp_only_f1": round(temp_f1, 3),
            "extra_metric": extra_metric,
        },
    }


app = FastAPI(title="SenseFusion API", version="0.2.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

EXPERIMENTS: dict[str, dict[str, Any]] = {}


@app.on_event("startup")
def _startup() -> None:
    EXPERIMENTS["A"] = _build_experiment("A")
    EXPERIMENTS["B"] = _build_experiment("B")
    if (ROOT / "data/external/ai4i2020.csv").exists():
        EXPERIMENTS["C"] = _build_experiment_c()


class EvaluateRequest(BaseModel):
    experiment: str = "A"
    condition_id: str = "0Nm_Normal"
    window_idx: int = 0
    seq_idx: int = 0
    fault_mode: str = "dropout"
    killed: dict[str, bool] = {}
    tracker_state: dict[str, str] = {}
    tracker_streaks: dict[str, int] = {}


@app.get("/api/experiments")
def get_experiments() -> dict[str, Any]:
    out = {}
    for eid, exp in EXPERIMENTS.items():
        out[eid] = {
            "id": eid,
            "title": exp["title"],
            "modalities": list(exp["modalities"]),
            "modality_meta": {m: {**MODALITY_META[m], "primary_feature": PRIMARY_FEATURE[m]} for m in exp["modalities"]},
            "conditions": exp["cids"],
            "total_windows": exp["total_windows"],
            "proof": exp["proof"],
        }
    return {"experiments": out}


@app.post("/api/evaluate")
def evaluate_window(req: EvaluateRequest) -> dict[str, Any]:
    exp = EXPERIMENTS.get(req.experiment)
    if not exp:
        raise HTTPException(status_code=404, detail="Unknown experiment")

    modalities: tuple[str, ...] = exp["modalities"]
    grp = exp["test_by_cid"].get(req.condition_id)
    if grp is None or len(grp) == 0:
        raise HTTPException(status_code=404, detail="Unknown condition_id")

    row = grp.iloc[req.window_idx % len(grp)]

    t0 = time.perf_counter()
    tracker = RecoveryTracker(probation_windows=3)
    tracker._state = dict(req.tracker_state)
    tracker._healthy_streak = dict(req.tracker_streaks)

    health_reports = {}
    waveforms: dict[str, dict[str, list[float]]] = {}
    for m in modalities:
        sig = exp["probe_windows"][m]
        clean_slice = [round(float(v), 4) for v in sig[:160, 0]]
        if req.killed.get(m, False):
            bad_sig = inject_sensor_fault(sig, req.fault_mode, seed=req.seq_idx + 1, severity=1.0, step_idx=2)
            health_reports[m] = exp["health_monitor"].assess_window(bad_sig, m)
            bad_slice = [round(float(v), 4) for v in bad_sig[:160, 0]]
        else:
            health_reports[m] = exp["health_monitor"].assess_window(sig, m)
            bad_slice = clean_slice
        waveforms[m] = {"clean": clean_slice, "actual": bad_slice}

    is_healthy = {m: not health_reports[m].is_sensor_fault for m in modalities}
    rec_states = tracker.update(is_healthy)
    healthy_mods = tuple(m for m in modalities if rec_states[m] == "HEALTHY")
    failed_mods = tuple(m for m in modalities if rec_states[m] != "HEALTHY")

    observed: dict[str, float] = {}
    for m in healthy_mods:
        for c in MODALITY_FEATURES[m]:
            observed[c] = float(row[c])

    reconstructed: dict[str, ReconstructedFeature] = {}
    if failed_mods and len(healthy_mods) >= 2:
        reconstructed = exp["recon"].reconstruct_window(observed, failed_mods)
    elif failed_mods:
        for m in failed_mods:
            for c in MODALITY_FEATURES[m]:
                reconstructed[c] = ReconstructedFeature(c, float("nan"), float("nan"), float("nan"), "UNAVAILABLE")

    rel_scores = {
        m: (
            health_reports[m].reliability
            if rec_states[m] == "HEALTHY"
            else (0.55 if rec_states[m] == "PROBATION" else health_reports[m].reliability)
        )
        for m in modalities
    }
    abstain, abstain_reason = exp["abstainer"].should_abstain(healthy_mods, rel_scores, reconstructed)

    merged = dict(observed)
    for k, v in reconstructed.items():
        if v.tag == "INFERRED":
            merged[k] = v.value

    pred, conf, probs = exp["clf"].predict_window(merged, healthy_mods)
    advice = advise_action(pred, conf, abstain, abstain_reason, healthy_mods, modalities)
    repair = rank_repair_priority(failed_mods, exp["recon"], modalities)
    receipt = build_trust_receipt(
        window_idx=int(row["window_idx"]),
        sensor_states=rec_states,
        observed_features=observed,
        reconstructed_features=reconstructed,
        prediction=pred,
        confidence=conf,
        abstained=abstain,
        advice=advice,
        repair_priority=repair,
    )
    latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    cards = {}
    for m in modalities:
        feat = PRIMARY_FEATURE[m]
        st_m = rec_states[m]
        streak, req_n = tracker.probation_progress(m)
        if feat in observed:
            cards[m] = {
                "tag": "OBSERVED",
                "value": round(observed[feat], 3),
                "lower": None,
                "upper": None,
                "state": st_m,
                "probation": f"{streak}/{req_n}" if st_m == "PROBATION" else None,
                "reliability": round(rel_scores[m], 2),
                "fault_reason": health_reports[m].fault_reason,
            }
        elif feat in reconstructed and reconstructed[feat].tag == "INFERRED":
            r = reconstructed[feat]
            cards[m] = {
                "tag": "INFERRED",
                "value": round(r.value, 3),
                "lower": round(r.lower, 3),
                "upper": round(r.upper, 3),
                "state": st_m,
                "probation": f"{streak}/{req_n}" if st_m == "PROBATION" else None,
                "reliability": round(rel_scores[m], 2),
                "fault_reason": health_reports[m].fault_reason,
            }
        else:
            cards[m] = {
                "tag": "UNAVAILABLE",
                "value": None,
                "lower": None,
                "upper": None,
                "state": st_m,
                "probation": None,
                "reliability": round(rel_scores[m], 2),
                "fault_reason": health_reports[m].fault_reason,
            }

    return {
        "seq_idx": req.seq_idx,
        "window_idx": int(row["window_idx"]),
        "latency_ms": latency_ms,
        "cards": cards,
        "waveforms": waveforms,
        "prediction": pred,
        "confidence": round(conf, 4),
        "probs": probs,
        "abstain": abstain,
        "abstain_reason": abstain_reason,
        "advice": advice,
        "repair_priority": repair,
        "receipt": receipt,
        "tracker_state": tracker._state,
        "tracker_streaks": tracker._healthy_streak,
    }


@app.post("/api/upload_csv")
async def upload_csv(experiment: str = "A", file: UploadFile = File(...)) -> dict[str, Any]:
    exp = EXPERIMENTS.get(experiment)
    if not exp:
        raise HTTPException(status_code=404, detail="Unknown experiment")
    df_up = pd.read_csv(file.file)
    needed = [c for m in exp["modalities"] for c in MODALITY_FEATURES[m]]
    missing_cols = [c for c in needed if c not in df_up.columns]
    if missing_cols:
        raise HTTPException(status_code=400, detail=f"Missing feature columns: {missing_cols[:5]}")
    if "condition_id" not in df_up.columns:
        df_up["condition_id"] = "Uploaded_CSV"
    if "window_idx" not in df_up.columns:
        df_up["window_idx"] = np.arange(len(df_up))
    for cid, grp in df_up.groupby("condition_id"):
        exp["test_by_cid"][str(cid)] = grp.sort_values("window_idx").reset_index(drop=True)
    new_cids = sorted(df_up["condition_id"].astype(str).unique().tolist())
    for c in new_cids:
        if c not in exp["cids"]:
            exp["cids"].insert(0, c)
    return {"uploaded_conditions": new_cids, "rows": int(len(df_up))}


dist_dir = ROOT / "frontend/dist"
if dist_dir.exists():
    app.mount("/", StaticFiles(directory=str(dist_dir), html=True), name="static")
