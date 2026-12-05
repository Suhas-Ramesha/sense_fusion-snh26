"""SenseFusion production Streamlit + Plotly operational console."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from sklearn.metrics import f1_score

from sensefusion.data.features import MODALITY_FEATURES
from sensefusion.data.simulator import simulate_recording
from sensefusion.data.splits import split_contiguous_blocks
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
from sensefusion.models.reconstructor import CrossModalReconstructor, MeanBaseline

st.set_page_config(
    page_title="SenseFusion — Sensor Outage & Uncertainty Console",
    layout="wide",
    initial_sidebar_state="collapsed",
)

MODALITIES: tuple[str, ...] = ("vibration", "acoustic", "temperature", "current")
PRIMARY_FEATURE: dict[str, str] = {
    "vibration": "vib_rms",
    "acoustic": "ac_rms",
    "temperature": "temp_mean_A",
    "current": "cur_rms_mean",
}
MODALITY_LABELS: dict[str, str] = {
    "vibration": "Vibration (25.6 kHz, 4-ch)",
    "acoustic": "Acoustic (51.2 kHz, 1-ch)",
    "temperature": "Temperature (25.6 kHz, 2-ch)",
    "current": "Motor Current (25.6 kHz, 3-ph)",
}


def _load_css() -> None:
    css_path = Path(__file__).parent / "style.css"
    if css_path.exists():
        st.markdown(f"<style>{css_path.read_text()}</style>", unsafe_allow_html=True)


@st.cache_resource(show_spinner="Fitting SenseFusion models on KAIST Experiment A...")
def load_pipeline() -> dict[str, Any]:
    sample_csv = Path("data/sample/kaist_exp_a_sample.csv")
    if sample_csv.exists():
        df = pd.read_csv(sample_csv)
        data_source = "KAIST Real Dataset (Exp A · 0 Nm)"
    else:
        cids = ["0Nm_Normal", "0Nm_BPFI_03", "0Nm_BPFI_10", "0Nm_BPFO_03", "0Nm_BPFO_10"]
        from sensefusion.data.features import extract_windows_dataframe
        df = pd.concat(
            [extract_windows_dataframe(simulate_recording(c, n_seconds=30, seed=10 + i)) for i, c in enumerate(cids)],
            ignore_index=True,
        )
        data_source = "SIMULATED (KAIST Fallback)"

    splits = split_contiguous_blocks(df, gap_windows=2)
    train_df, cal_df, test_df = splits["train"], splits["cal"], splits["test"]

    recon = CrossModalReconstructor(MODALITIES).fit(train_df).calibrate(cal_df)
    mean_bl = MeanBaseline(MODALITIES).fit(train_df)
    clf = ModalityMaskedClassifier(MODALITIES).fit(train_df)
    abstainer = AbstentionPolicy(min_healthy_modalities=2).fit(recon, cal_df)

    # Fit SensorHealthMonitor on clean baseline windows & keep a sample probe window per modality
    probe_rec = simulate_recording("0Nm_Normal", n_seconds=8, seed=42, include_acoustic=True)
    health_monitor = SensorHealthMonitor().fit({m: probe_rec[m][:5] for m in MODALITIES})
    probe_windows = {m: probe_rec[m][5] for m in MODALITIES}

    # Precompute Proof tab metrics on held-out test_df
    recon_rows = []
    cov_list = []
    for mod in MODALITIES:
        cols = MODALITY_FEATURES[mod]
        stds = np.maximum(train_df[cols].std().to_numpy(), 1e-6)
        yt = test_df[cols].to_numpy()
        pm = mean_bl.predict_df(test_df, (mod,))[cols].to_numpy()
        pr = recon.predict_df(test_df, (mod,))[cols].to_numpy()
        nmae_mean = float(np.mean(np.abs(yt - pm) / stds))
        nmae_recon = float(np.mean(np.abs(yt - pr) / stds))

        mod_cov = []
        for _, row in test_df.iterrows():
            obs = {c: float(row[c]) for m in MODALITIES if m != mod for c in MODALITY_FEATURES[m]}
            res = recon.reconstruct_window(obs, (mod,))
            for c in cols:
                mod_cov.append(float(res[c].lower <= row[c] <= res[c].upper))
        cov_m = float(np.mean(mod_cov))
        cov_list.extend(mod_cov)

        y_true = test_df["fault_class"].to_numpy()
        f1_mean = f1_score(y_true, clf.predict_df(mean_bl.predict_df(test_df, (mod,)), [m for m in MODALITIES if m != mod]), average="macro")
        f1_recon = f1_score(y_true, clf.predict_df(recon.predict_df(test_df, (mod,)), [m for m in MODALITIES if m != mod]), average="macro")

        recon_rows.append({
            "Outage": mod,
            "Mean nMAE": round(nmae_mean, 3),
            "Recon nMAE": round(nmae_recon, 3),
            "90% Coverage": f"{cov_m:.1%}",
            "Mean-Fill F1": round(f1_mean, 3),
            "Recon F1": round(f1_recon, 3),
        })

    # Temperature-only baseline check
    from sklearn.ensemble import HistGradientBoostingClassifier
    temp_clf = HistGradientBoostingClassifier(max_iter=40, random_state=42).fit(
        train_df[MODALITY_FEATURES["temperature"]], train_df["fault_class"]
    )
    temp_f1 = f1_score(test_df["fault_class"], temp_clf.predict(test_df[MODALITY_FEATURES["temperature"]]), average="macro")
    all_f1 = f1_score(test_df["fault_class"], clf.predict_df(test_df, MODALITIES), average="macro")

    return {
        "data_source": data_source,
        "df": df,
        "test_df": test_df,
        "recon": recon,
        "clf": clf,
        "abstainer": abstainer,
        "health_monitor": health_monitor,
        "probe_windows": probe_windows,
        "proof_table": pd.DataFrame(recon_rows),
        "overall_coverage": float(np.mean(cov_list)),
        "all_sensors_f1": float(all_f1),
        "temp_only_f1": float(temp_f1),
    }


def _evaluate_window(
    pipe: dict[str, Any],
    row: pd.Series,
    killed: dict[str, bool],
    fault_mode: str,
    tracker: RecoveryTracker,
) -> dict[str, Any]:
    health_reports = {}
    for m in MODALITIES:
        sig = pipe["probe_windows"][m]
        if killed.get(m, False):
            sig = inject_sensor_fault(sig, fault_mode, seed=int(row["window_idx"]) + 1, severity=1.0, step_idx=2)
        health_reports[m] = pipe["health_monitor"].assess_window(sig, m)

    is_healthy = {m: not health_reports[m].is_sensor_fault for m in MODALITIES}
    rec_states = tracker.update(is_healthy)

    healthy_mods = tuple(m for m in MODALITIES if rec_states[m] == "HEALTHY")
    failed_mods = tuple(m for m in MODALITIES if rec_states[m] != "HEALTHY")

    observed: dict[str, float] = {}
    for m in healthy_mods:
        for c in MODALITY_FEATURES[m]:
            observed[c] = float(row[c])

    reconstructed = {}
    if failed_mods and len(healthy_mods) >= 2:
        reconstructed = pipe["recon"].reconstruct_window(observed, failed_mods)
    elif failed_mods:
        from sensefusion.models.reconstructor import ReconstructedFeature
        for m in failed_mods:
            for c in MODALITY_FEATURES[m]:
                reconstructed[c] = ReconstructedFeature(c, float("nan"), float("nan"), float("nan"), "UNAVAILABLE")

    rel_scores = {
        m: (health_reports[m].reliability if rec_states[m] == "HEALTHY" else (0.55 if rec_states[m] == "PROBATION" else health_reports[m].reliability))
        for m in MODALITIES
    }
    abstain, abstain_reason = pipe["abstainer"].should_abstain(healthy_mods, rel_scores, reconstructed)

    merged = dict(observed)
    for k, v in reconstructed.items():
        if v.tag == "INFERRED":
            merged[k] = v.value

    pred, conf, probs = pipe["clf"].predict_window(merged, healthy_mods)
    advice = advise_action(pred, conf, abstain, abstain_reason, healthy_mods, MODALITIES)
    repair = rank_repair_priority(failed_mods, pipe["recon"], MODALITIES)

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

    return {
        "rec_states": rec_states,
        "health_reports": health_reports,
        "reliability": rel_scores,
        "observed": observed,
        "reconstructed": reconstructed,
        "abstain": abstain,
        "abstain_reason": abstain_reason,
        "prediction": pred,
        "confidence": conf,
        "probs": probs,
        "advice": advice,
        "repair": repair,
        "receipt": receipt,
        "fault_mode": fault_mode,
    }


def _history_entry(idx: int, res: dict[str, Any]) -> dict[str, Any]:
    """Capture per-modality observed/inferred/unavailable state for chart replay."""
    entry: dict[str, Any] = {"idx": idx}
    for mod in MODALITIES:
        feat = PRIMARY_FEATURE[mod]
        if feat in res["observed"]:
            entry[mod] = {
                "obs_val": res["observed"][feat],
                "inf_val": None,
                "lo": None,
                "hi": None,
                "tag": "OBSERVED",
            }
        elif feat in res["reconstructed"] and res["reconstructed"][feat].tag == "INFERRED":
            r = res["reconstructed"][feat]
            entry[mod] = {
                "obs_val": None,
                "inf_val": r.value,
                "lo": r.lower,
                "hi": r.upper,
                "tag": "INFERRED",
            }
        else:
            entry[mod] = {
                "obs_val": None,
                "inf_val": None,
                "lo": None,
                "hi": None,
                "tag": "UNAVAILABLE",
            }
    return entry


def _build_replay_chart(history: list[dict[str, Any]], focus_mod: str) -> go.Figure:
    feat = PRIMARY_FEATURE[focus_mod]
    xs = [h["idx"] for h in history]
    pts = [h.get(focus_mod, {"obs_val": None, "inf_val": None, "lo": None, "hi": None, "tag": "UNAVAILABLE"}) for h in history]
    obs_y = [p["obs_val"] for p in pts]
    inf_y = [p["inf_val"] for p in pts]
    lo_y = [p["lo"] for p in pts]
    hi_y = [p["hi"] for p in pts]

    fig = go.Figure()

    # Conformal 90% shaded band for inferred segments
    band_x, band_hi, band_lo = [], [], []
    for x, l, u in zip(xs, lo_y, hi_y):
        if l is not None and u is not None:
            band_x.append(x)
            band_hi.append(u)
            band_lo.append(l)
    if band_x:
        fig.add_trace(
            go.Scatter(
                x=band_x + band_x[::-1],
                y=band_hi + band_lo[::-1],
                fill="toself",
                fillcolor="rgba(210, 153, 34, 0.18)",
                line=dict(color="rgba(210, 153, 34, 0)"),
                name="90% Conformal Band (INFERRED)",
                hoverinfo="skip",
            )
        )

    fig.add_trace(
        go.Scatter(
            x=xs,
            y=obs_y,
            mode="lines+markers",
            name="OBSERVED",
            line=dict(color="#2EA043", width=2.5, shape="spline", smoothing=0.5),
            marker=dict(size=6, color="#2EA043"),
            connectgaps=False,
        )
    )
    fig.add_trace(
        go.Scatter(
            x=xs,
            y=inf_y,
            mode="lines+markers",
            name="INFERRED (Conformal Median)",
            line=dict(color="#D29922", width=2.5, dash="dash", shape="spline", smoothing=0.5),
            marker=dict(size=6, symbol="diamond", color="#D29922"),
            connectgaps=False,
        )
    )

    # Group contiguous UNAVAILABLE windows into a single clean shaded span (no overlapping labels)
    unavail_xs = [x for x, p in zip(xs, pts) if p["tag"] == "UNAVAILABLE"]
    if unavail_xs:
        fig.add_trace(
            go.Scatter(
                x=unavail_xs,
                y=[0.0] * len(unavail_xs),
                mode="markers",
                name="UNAVAILABLE",
                marker=dict(size=8, symbol="x", color="#F85149"),
            )
        )
        spans: list[tuple[int, int]] = []
        start = prev = unavail_xs[0]
        for x in unavail_xs[1:]:
            if x == prev + 1:
                prev = x
            else:
                spans.append((start, prev))
                start = prev = x
        spans.append((start, prev))
        for s, e in spans:
            fig.add_vrect(
                x0=s - 0.35,
                x1=e + 0.35,
                fillcolor="rgba(248, 81, 73, 0.10)",
                line_width=1,
                line_dash="dot",
                line_color="rgba(248, 81, 73, 0.55)",
                annotation_text="UNAVAILABLE",
                annotation_position="top",
                annotation_font=dict(color="#F85149", size=10, family="JetBrains Mono"),
            )

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#161B22",
        plot_bgcolor="#0F1117",
        font=dict(family="Inter, sans-serif", color="#E6EDF3", size=12),
        margin=dict(l=52, r=20, t=64, b=44),
        height=350,
        title=dict(text=f"Telemetry Replay — {focus_mod.title()} ({feat})", font=dict(size=14, color="#E6EDF3"), y=0.96),
        xaxis=dict(
            title=dict(text="Window (1 s)", font=dict(color="#8B949E")),
            tickfont=dict(color="#8B949E"),
            gridcolor="#262C36",
            zeroline=False,
        ),
        yaxis=dict(
            title=dict(text=feat, font=dict(color="#8B949E")),
            tickfont=dict(color="#8B949E"),
            gridcolor="#262C36",
            zeroline=False,
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.01,
            xanchor="left",
            x=0,
            font=dict(color="#E6EDF3", size=11),
        ),
    )
    return fig


def main() -> None:
    _load_css()
    pipe = load_pipeline()

    if "step_idx" not in st.session_state:
        st.session_state.step_idx = 0
        st.session_state.seq_idx = 0
        st.session_state.tracker = RecoveryTracker(probation_windows=3)
        st.session_state.history = []
        st.session_state.events = []

    logo_svg = (
        '<svg class="sf-logo" viewBox="0 0 36 36" fill="none" xmlns="http://www.w3.org/2000/svg">'
        '<rect x="1.5" y="1.5" width="33" height="33" rx="8" fill="#1C2128" stroke="#262C36" stroke-width="1.5"/>'
        '<path d="M7 22L12 12L17 24L22 10L26 18L29 15" stroke="#58A6FF" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>'
        '<circle cx="12" cy="12" r="2.2" fill="#2EA043"/>'
        '<circle cx="22" cy="10" r="2.2" fill="#D29922"/>'
        '</svg>'
    )
    st.markdown(
        f"""
        <div class="sf-topbar">
          <div class="sf-brand">
            {logo_svg}
            <div>
              <div class="sf-brand-title">SenseFusion</div>
              <div class="sf-brand-sub">Industrial Sensor Outage &amp; Conformal Uncertainty Console</div>
            </div>
          </div>
          <span class="sf-pill observed"><span class="sf-live-dot"></span>{pipe["data_source"]}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Top controls row: Condition (Normal first!), Run demo, Step +1 s, Reset, CSV upload
    c1, c2, c3, c4, c5 = st.columns([2.0, 1.0, 1.0, 0.8, 2.2])
    with c1:
        raw_cids = sorted(pipe["df"]["condition_id"].unique().tolist())
        cids = (["0Nm_Normal"] + [c for c in raw_cids if c != "0Nm_Normal"]) if "0Nm_Normal" in raw_cids else raw_cids
        selected_cid = st.selectbox("Machine Recording", cids, index=0)
    with c2:
        st.write("")
        run_demo = st.button("Run demo", type="primary", use_container_width=True)
    with c3:
        st.write("")
        step_next = st.button("Step +1 s", use_container_width=True)
    with c4:
        st.write("")
        reset_btn = st.button("Reset", use_container_width=True)
    with c5:
        uploaded = st.file_uploader("CSV Feature Replay (optional)", type=["csv"], label_visibility="collapsed")

    active_df = pd.read_csv(uploaded) if uploaded is not None else pipe["test_df"]
    cond_df = active_df[active_df["condition_id"] == selected_cid] if "condition_id" in active_df.columns and selected_cid in active_df["condition_id"].values else active_df
    cond_df = cond_df.reset_index(drop=True)

    # Main 2-column operational layout
    left_col, right_col = st.columns([1.85, 1.15], gap="large")

    with right_col:
        st.markdown('<div class="sf-section-head">Break-it Control Board</div>', unsafe_allow_html=True)
        fault_mode = st.selectbox("Injected Fault Mode", ["dropout", "flatline", "noise", "clipping", "drift", "packet_loss"])
        killed: dict[str, bool] = {}
        t1, t2 = st.columns(2)
        with t1:
            killed["vibration"] = st.toggle("Kill Vibration", value=False)
            killed["temperature"] = st.toggle("Kill Temperature", value=False)
        with t2:
            killed["acoustic"] = st.toggle("Kill Acoustic", value=False)
            killed["current"] = st.toggle("Kill Current", value=False)

    rec_changed = st.session_state.get("prev_cid") != selected_cid
    toggled_changed = st.session_state.get("prev_killed") != killed or st.session_state.get("prev_fault_mode") != fault_mode
    st.session_state.prev_cid = selected_cid
    st.session_state.prev_killed = dict(killed)
    st.session_state.prev_fault_mode = fault_mode

    if reset_btn or rec_changed or "last_res" not in st.session_state:
        st.session_state.history = []
        st.session_state.events = []
        st.session_state.tracker = RecoveryTracker(probation_windows=3)
        st.session_state.step_idx = 0
        st.session_state.seq_idx = 0
        # Seed 4 initial windows so the chart starts as a fluid line
        seed_n = min(4, len(cond_df))
        for k in range(seed_n):
            res = _evaluate_window(pipe, cond_df.iloc[k], killed, fault_mode, st.session_state.tracker)
            st.session_state.history.append(_history_entry(st.session_state.seq_idx, res))
            st.session_state.seq_idx += 1
            st.session_state.events.append({
                "Window": k,
                "Prediction": res["prediction"],
                "Confidence": f"{res['confidence']:.0%}",
                "Advice": res["advice"]["action"],
                "Vib State": res["rec_states"]["vibration"],
            })
            st.session_state.last_res = res
        st.session_state.step_idx = max(0, seed_n - 1)
    elif run_demo:
        st.session_state.history = []
        st.session_state.events = []
        st.session_state.tracker = RecoveryTracker(probation_windows=3)
        st.session_state.step_idx = 0
        st.session_state.seq_idx = 0
        # Run 8 windows: healthy -> kill vibration -> restore through probation
        for k in range(min(8, len(cond_df))):
            demo_kill = {"vibration": (2 <= k <= 3), "acoustic": False, "temperature": False, "current": False}
            res = _evaluate_window(pipe, cond_df.iloc[k], demo_kill, fault_mode, st.session_state.tracker)
            st.session_state.history.append(_history_entry(st.session_state.seq_idx, res))
            st.session_state.seq_idx += 1
            st.session_state.events.append({
                "Window": k,
                "Prediction": res["prediction"],
                "Confidence": f"{res['confidence']:.0%}",
                "Advice": res["advice"]["action"],
                "Vib State": res["rec_states"]["vibration"],
            })
            st.session_state.last_res = res
        st.session_state.step_idx = min(7, len(cond_df) - 1)
    elif step_next or toggled_changed:
        if step_next:
            st.session_state.step_idx = (st.session_state.step_idx + 1) % max(1, len(cond_df))
        idx = st.session_state.step_idx
        res = _evaluate_window(pipe, cond_df.iloc[idx], killed, fault_mode, st.session_state.tracker)
        st.session_state.history.append(_history_entry(st.session_state.seq_idx, res))
        st.session_state.seq_idx += 1
        st.session_state.history = st.session_state.history[-24:]
        st.session_state.events.append({
            "Window": idx,
            "Prediction": res["prediction"],
            "Confidence": f"{res['confidence']:.0%}",
            "Advice": res["advice"]["action"],
            "Vib State": res["rec_states"]["vibration"],
        })
        st.session_state.events = st.session_state.events[-24:]
        st.session_state.last_res = res

    res = st.session_state.last_res

    with left_col:
        # 4 Sensor Cards in 2x2 grid
        sc1, sc2 = st.columns(2)
        for i, mod in enumerate(MODALITIES):
            state = res["rec_states"][mod]
            rep_m = res["health_reports"][mod]
            if state == "PROBATION":
                streak, req = st.session_state.tracker.probation_progress(mod)
                state_display = f"PROBATION ({streak}/{req})"
            elif state == "FAILED" and rep_m.fault_reason:
                state_display = f"FAILED ({rep_m.fault_reason})"
            else:
                state_display = state
            rel = res["reliability"][mod]
            feat = PRIMARY_FEATURE[mod]
            if feat in res["observed"]:
                tag_cls, tag_txt = "observed", "OBSERVED"
                val_str = f"{res['observed'][feat]:.3f}"
                card_cls = "healthy"
            elif feat in res["reconstructed"] and res["reconstructed"][feat].tag == "INFERRED":
                r = res["reconstructed"][feat]
                tag_cls, tag_txt = "inferred", "INFERRED"
                val_str = f"{r.value:.3f} [{r.lower:.2f}, {r.upper:.2f}]"
                card_cls = "degraded"
            else:
                tag_cls, tag_txt = "unavailable", "UNAVAILABLE"
                val_str = "—"
                card_cls = "failed"

            target_col = sc1 if i % 2 == 0 else sc2
            with target_col:
                st.markdown(
                    f"""
                    <div class="sf-sensor-card {card_cls}">
                      <div class="sf-card-head">
                        <span class="sf-sensor-name">{MODALITY_LABELS[mod]}</span>
                        <span class="sf-pill {tag_cls}">{tag_txt}</span>
                      </div>
                      <div class="sf-metric-row">
                        <span>{feat}</span>
                        <span class="mono">{val_str}</span>
                      </div>
                      <div class="sf-metric-row">
                        <span>State / Reliability</span>
                        <span class="mono">{state_display} · {rel:.0%}</span>
                      </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        focus_mod = st.selectbox("Chart Modality", list(MODALITIES), index=0)
        fig = _build_replay_chart(st.session_state.history, focus_mod)
        st.plotly_chart(fig, use_container_width=True)

        # Show actual corrupted vs clean 1s waveform snippet when focus_mod (or any sensor) is killed
        killed_mods = [m for m in MODALITIES if killed.get(m, False)]
        if killed_mods:
            wf_mod = focus_mod if killed.get(focus_mod, False) else killed_mods[0]
            clean_sig = pipe["probe_windows"][wf_mod][:400, 0]
            bad_sig = inject_sensor_fault(pipe["probe_windows"][wf_mod], fault_mode, seed=st.session_state.seq_idx + 1, severity=1.0, step_idx=2)[:400, 0]
            wf_fig = go.Figure()
            wf_fig.add_trace(go.Scatter(y=clean_sig, mode="lines", name="Clean Reference", line=dict(color="#2EA043", width=1.5, dash="dot")))
            wf_fig.add_trace(go.Scatter(y=bad_sig, mode="lines", name=f"Sensor Output ({fault_mode})", line=dict(color="#F85149", width=2)))
            wf_fig.update_layout(
                template="plotly_dark",
                paper_bgcolor="#161B22",
                plot_bgcolor="#0F1117",
                font=dict(family="Inter, sans-serif", color="#E6EDF3", size=11),
                margin=dict(l=44, r=16, t=42, b=28),
                height=200,
                title=dict(text=f"What the Broken Sensor Sent — {wf_mod.title()} ({fault_mode})", font=dict(size=13, color="#E6EDF3")),
                xaxis=dict(title="Sample (first 400)", gridcolor="#262C36", tickfont=dict(color="#8B949E")),
                yaxis=dict(gridcolor="#262C36", tickfont=dict(color="#8B949E")),
                legend=dict(orientation="h", y=1.15, x=0, font=dict(color="#E6EDF3", size=10)),
            )
            st.plotly_chart(wf_fig, use_container_width=True)

    with right_col:
        act = res["advice"]["action"]
        act_cls = "continue" if act == "Continue" else ("inspect" if act == "Inspect" else "stop")
        st.markdown(
            f"""
            <div class="sf-panel">
              <div class="sf-panel-title">Machine State &amp; Safe Action Advice</div>
              <div class="sf-advice-box {act_cls}">
                <div style="font-size:16px;font-weight:700;">Advice: {act}</div>
                <div style="font-size:13px;color:#8B949E;margin-top:4px;">{res["advice"]["reason"]}</div>
              </div>
              <div class="sf-metric-row"><span>Predicted State</span><span class="mono">{res["prediction"]} ({res["confidence"]:.0%})</span></div>
              <div class="sf-metric-row"><span>Abstention</span><span class="mono">{"YES — " + res["abstain_reason"] if res["abstain"] else "NO"}</span></div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown('<div class="sf-section-head">Repair Priority (Calibration-Estimated)</div>', unsafe_allow_html=True)
        if res["repair"]:
            for item in res["repair"]:
                st.markdown(
                    f'<div class="sf-metric-row"><span>#{item["rank"]} Restore {item["modality"]}</span>'
                    f'<span class="mono">−{item["uncertainty_reduction"]:.3f} norm width</span></div>',
                    unsafe_allow_html=True,
                )
        else:
            st.caption("All sensors healthy — no repair needed.")

    # Secondary Data Room Tabs
    tab_proof, tab_receipt, tab_events = st.tabs(["Proof & Calibration", "Trust Receipt (JSON)", "Event Log"])
    with tab_proof:
        m1, m2, m3 = st.columns(3)
        m1.metric("90% Conformal Coverage (Test)", f"{pipe['overall_coverage']:.1%}")
        m2.metric("All-Sensors Macro F1", f"{pipe['all_sensors_f1']:.3f}")
        m3.metric("Temp-Only Macro F1 (Leakage Check)", f"{pipe['temp_only_f1']:.3f}")
        st.dataframe(pipe["proof_table"], use_container_width=True, hide_index=True)
        st.caption(
            "Where reconstruction does not help: simultaneous >= 3 sensor outages trigger abstention; "
            "temperature alone cannot separate transient high-frequency bearing impacts."
        )
    with tab_receipt:
        receipt_json = json.dumps(res["receipt"], indent=2)
        st.download_button(
            "Download Trust Receipt JSON",
            data=receipt_json,
            file_name=f"trust_receipt_w{res['receipt']['window_idx']}.json",
            mime="application/json",
        )
        st.json(res["receipt"])
    with tab_events:
        if st.session_state.events:
            st.dataframe(pd.DataFrame(st.session_state.events), use_container_width=True, hide_index=True)
        else:
            st.caption("No events recorded yet.")


if __name__ == "__main__":
    main()
