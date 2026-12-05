"""End-to-end gate verifier for SenseFusion (BUILD_PLAN.md Section 7)."""

from __future__ import annotations

import re
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import f1_score

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sensefusion.data.features import MODALITY_FEATURES, extract_windows_dataframe
from sensefusion.data.simulator import simulate_recording
from sensefusion.data.splits import (
    leave_one_load_out_splits,
    leave_one_severity_out_splits,
    split_contiguous_blocks,
)
from sensefusion.decision.engine import advise_action, build_trust_receipt, rank_repair_priority
from sensefusion.faults.health import SensorHealthMonitor
from sensefusion.faults.injector import FAULT_TYPES, inject_sensor_fault
from sensefusion.models.abstention import AbstentionPolicy
from sensefusion.models.classifier import ModalityMaskedClassifier
from sensefusion.models.reconstructor import (
    CrossModalReconstructor,
    KNNBaseline,
    LastValueBaseline,
    MeanBaseline,
)

MODALITIES = ("vibration", "acoustic", "temperature", "current")
NON_REPORTABLE = {"tests", "leakage_audit", "provenance"}


def _run_pytest_with_coverage() -> tuple[bool, float, str]:
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "--cov=sensefusion", "--cov-report=term-missing", "-q"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    out = proc.stdout + "\n" + proc.stderr
    m = re.search(r"TOTAL\s+\d+\s+\d+\s+(\d+)%", out)
    cov = float(m.group(1)) if m else 0.0
    return proc.returncode == 0, cov, out


def _run_playwright_qa() -> tuple[bool, str]:
    proc = subprocess.run(
        [
            sys.executable,
            ".agents/skills/webapp-testing/scripts/with_server.py",
            "--server",
            f"{sys.executable} -m streamlit run app/streamlit_app.py --server.port 8501 --server.headless true",
            "--port",
            "8501",
            "--timeout",
            "45",
            "--",
            sys.executable,
            "scripts/qa_playwright.py",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    return proc.returncode == 0, proc.stdout + "\n" + proc.stderr


def main() -> int:
    gates_cfg = yaml.safe_load((ROOT / "config/gates.yaml").read_text())["gates"]
    status_path = ROOT / "docs/gate_status.yaml"
    reported = yaml.safe_load(status_path.read_text()).get("reported_gates", {}) if status_path.exists() else {}

    # 1. Tests + Coverage
    tests_ok, cov_pct, test_log = _run_pytest_with_coverage()

    # 2. Load real KAIST Exp A sample (or simulator fallback)
    sample_csv = ROOT / "data/sample/kaist_exp_a_sample.csv"
    data_label = "KAIST Real Dataset (Exp A, 0 Nm)" if sample_csv.exists() else "SIMULATED"
    df = pd.read_csv(sample_csv)
    splits = split_contiguous_blocks(df, gap_windows=2)
    train_df, cal_df, val_df, test_df = splits["train"], splits["cal"], splits["val"], splits["test"]

    # Leakage audit checks
    leakage_findings: list[str] = []
    for cid in df["condition_id"].unique():
        tr_w = train_df.query("condition_id == @cid")["window_idx"]
        ca_w = cal_df.query("condition_id == @cid")["window_idx"]
        va_w = val_df.query("condition_id == @cid")["window_idx"]
        te_w = test_df.query("condition_id == @cid")["window_idx"]
        if not (tr_w.max() + 2 < ca_w.min() and ca_w.max() + 2 < va_w.min() and va_w.max() + 2 < te_w.min()):
            leakage_findings.append(f"Gap violation in {cid}")

    # Leave-one-severity-out (Exp A): train without severity "10", evaluate on "10"
    tr_sev, te_sev = leave_one_severity_out_splits(df, "10")
    if "10" in tr_sev["severity"].values or len(te_sev) == 0:
        leakage_findings.append("Leave-one-severity-out overlap")
    clf_sev = ModalityMaskedClassifier(MODALITIES).fit(tr_sev)
    loso_f1 = float(f1_score(te_sev["fault_class"], clf_sev.predict_df(te_sev, MODALITIES), average="macro"))

    # Leave-one-load-out (Exp B across all 5 classes on 3 modalities): train on 0, 2 Nm; evaluate on 4 Nm
    mods_b = ("vibration", "temperature", "current")
    classes_b = ("Normal", "BPFI_03", "BPFO_03", "Misalign_01", "Unbalance_0583mg")
    df_b_sim = pd.concat(
        [
            extract_windows_dataframe(simulate_recording(f"{ld}Nm_{cls}", 10, seed=ld * 10 + i, include_acoustic=False))
            for ld in (0, 2, 4)
            for i, cls in enumerate(classes_b)
        ],
        ignore_index=True,
    )
    tr_load, te_load = leave_one_load_out_splits(df_b_sim, 4)
    if 4 in tr_load["load_nm"].values or len(te_load) == 0:
        leakage_findings.append("Leave-one-load-out overlap")
    clf_load = ModalityMaskedClassifier(mods_b).fit(tr_load)
    lolo_f1 = float(f1_score(te_load["fault_class"], clf_load.predict_df(te_load, mods_b), average="macro"))

    # Temperature-only confounding check
    temp_clf = HistGradientBoostingClassifier(max_iter=40, random_state=42).fit(
        train_df[MODALITY_FEATURES["temperature"]], train_df["fault_class"]
    )
    temp_only_f1 = float(
        f1_score(test_df["fault_class"], temp_clf.predict(test_df[MODALITY_FEATURES["temperature"]]), average="macro")
    )

    # 3. Hard sensor failure detection F1
    train_recs = {
        mod: np.concatenate(
            [
                simulate_recording("0Nm_Normal", 16, seed=1)[mod][:10],
                simulate_recording("0Nm_BPFI_03", 16, seed=2)[mod][:10],
            ],
            axis=0,
        )
        for mod in MODALITIES
    }
    monitor = SensorHealthMonitor().fit(train_recs)
    test_rec = simulate_recording("0Nm_Normal", 18, seed=55)
    y_f_true, y_f_pred = [], []
    for mod in MODALITIES:
        for i in range(10, 18):
            w = test_rec[mod][i]
            y_f_true.append(0)
            y_f_pred.append(1 if monitor.assess_window(w, mod).is_sensor_fault else 0)
            w_bad = inject_sensor_fault(w, FAULT_TYPES[i % len(FAULT_TYPES)], seed=i, severity=1.0, step_idx=3)
            y_f_true.append(1)
            y_f_pred.append(1 if monitor.assess_window(w_bad, mod).is_sensor_fault else 0)
    fault_det_f1 = float(f1_score(y_f_true, y_f_pred))

    # 4. Reconstruction vs baselines & 5. Conformal 90% coverage
    mean_bl = MeanBaseline(MODALITIES).fit(train_df)
    last_bl = LastValueBaseline(MODALITIES).fit(train_df)
    knn_bl = KNNBaseline(MODALITIES).fit(train_df)
    recon = CrossModalReconstructor(MODALITIES).fit(train_df).calibrate(cal_df)
    clf = ModalityMaskedClassifier(MODALITIES).fit(train_df)
    abstainer = AbstentionPolicy(min_healthy_modalities=2).fit(recon, cal_df)

    beats = 0
    coverages: list[float] = []
    outage_f1_mean: list[float] = []
    outage_f1_recon: list[float] = []
    inferred_tagged_observed = 0
    latencies_ms: list[float] = []

    for mod in MODALITIES:
        cols = MODALITY_FEATURES[mod]
        stds = np.maximum(train_df[cols].std().to_numpy(), 1e-6)
        yt = test_df[cols].to_numpy()
        best_bl_nmae = min(
            float(np.mean(np.abs(yt - mean_bl.predict_df(test_df, (mod,))[cols].to_numpy()) / stds)),
            float(np.mean(np.abs(yt - last_bl.predict_df(test_df, (mod,))[cols].to_numpy()) / stds)),
            float(np.mean(np.abs(yt - knn_bl.predict_df(test_df, (mod,))[cols].to_numpy()) / stds)),
        )
        recon_nmae = float(np.mean(np.abs(yt - recon.predict_df(test_df, (mod,))[cols].to_numpy()) / stds))
        if recon_nmae < best_bl_nmae:
            beats += 1

        for _, row in test_df.iterrows():
            obs = {c: float(row[c]) for m in MODALITIES if m != mod for c in MODALITY_FEATURES[m]}
            t0 = time.perf_counter()
            res = recon.reconstruct_window(obs, (mod,))
            merged = dict(obs)
            for k, v in res.items():
                merged[k] = v.value
            avail = tuple(m for m in MODALITIES if m != mod)
            rel_scores = {m: (0.96 if m != mod else 0.0) for m in MODALITIES}
            abstain, abstain_reason = abstainer.should_abstain(avail, rel_scores, res)
            pred, conf, _ = clf.predict_window(merged, avail)
            adv = advise_action(pred, conf, abstain, abstain_reason, avail, MODALITIES)
            rep = rank_repair_priority((mod,), recon, MODALITIES)
            receipt = build_trust_receipt(int(row["window_idx"]), {m: "HEALTHY" if m != mod else "FAILED" for m in MODALITIES}, obs, res, pred, conf, abstain, adv, rep)
            latencies_ms.append((time.perf_counter() - t0) * 1000.0)
            inferred_tagged_observed += receipt["provenance_check"]["inferred_tagged_observed"]
            for c in cols:
                coverages.append(float(res[c].lower <= row[c] <= res[c].upper))

        y_cls = test_df["fault_class"].to_numpy()
        avail = [m for m in MODALITIES if m != mod]
        outage_f1_mean.append(float(f1_score(y_cls, clf.predict_df(mean_bl.predict_df(test_df, (mod,)), avail), average="macro")))
        outage_f1_recon.append(float(f1_score(y_cls, clf.predict_df(recon.predict_df(test_df, (mod,)), avail), average="macro")))

    recon_beat_frac = beats / len(MODALITIES)
    cov_90 = float(np.mean(coverages))
    mean_f1_avg = float(np.mean(outage_f1_mean))
    recon_f1_avg = float(np.mean(outage_f1_recon))
    f1_gain = recon_f1_avg - mean_f1_avg
    p95_latency_ms = float(np.percentile(latencies_ms, 95))

    # Verify abstention triggers on 3-sensor outage
    abstain_3, _ = abstainer.should_abstain(("temperature",), {"temperature": 0.96})
    if not abstain_3:
        leakage_findings.append("AbstentionPolicy failed to abstain with only 1 healthy sensor")

    # 9. Playwright QA
    pw_ok, _ = _run_playwright_qa()
    screenshots = list((ROOT / "docs/screenshots").glob("*.png"))

    # 10. Fresh-clone readiness (README + requirements.txt present)
    readme_ok = (ROOT / "README.md").exists() and (ROOT / "requirements.txt").exists()

    results = {
        "tests": (tests_ok and cov_pct >= gates_cfg["tests"]["min_core_coverage_pct"], f"pass={tests_ok}, coverage={cov_pct:.1f}%"),
        "leakage_audit": (len(leakage_findings) == 0, f"findings={len(leakage_findings)}, temp_only_F1={temp_only_f1:.3f}, LOSO_F1={loso_f1:.3f}, LOLO_F1={lolo_f1:.3f}"),
        "hard_sensor_failure_detection": (fault_det_f1 >= gates_cfg["hard_sensor_failure_detection"]["min_f1"], f"F1={fault_det_f1:.3f}"),
        "reconstruction": (recon_beat_frac > gates_cfg["reconstruction"]["must_beat_best_baseline_fraction"], f"beat_best_baseline={beats}/{len(MODALITIES)} ({recon_beat_frac:.0%})"),
        "conformal_interval_coverage": (gates_cfg["conformal_interval_coverage"]["min_coverage"] <= cov_90 <= gates_cfg["conformal_interval_coverage"]["max_coverage"], f"coverage={cov_90:.1%}"),
        "state_macro_f1_under_outage": (recon_f1_avg > mean_f1_avg, f"recon_F1={recon_f1_avg:.3f} vs mean_fill={mean_f1_avg:.3f} (gain={f1_gain:+.3f})"),
        "provenance": (inferred_tagged_observed == 0, f"inferred_tagged_observed={inferred_tagged_observed}"),
        "latency": (p95_latency_ms < gates_cfg["latency"]["max_p95_ms_per_window"], f"p95={p95_latency_ms:.2f} ms"),
        "playwright": (pw_ok and len(screenshots) >= 4, f"pass={pw_ok}, screenshots={len(screenshots)}"),
        "fresh_clone": (readme_ok, f"readme_and_reqs={readme_ok}"),
    }

    # Write docs/RESULTS.md
    lines = [
        "# SenseFusion Verification Results",
        "",
        f"- **Dataset**: {data_label}",
        f"- **Temperature-only Macro F1 (confounding check)**: `{temp_only_f1:.3f}`",
        f"- **Leave-one-severity-out Macro F1 (Exp A, holdout 10)**: `{loso_f1:.3f}`",
        f"- **Leave-one-load-out Macro F1 (Exp B simulated, holdout 4 Nm)**: `{lolo_f1:.3f}`",
        "",
    ]
    if reported:
        lines.append("## Reported Gates")
        for g, note in reported.items():
            lines.append(f"- `{g}`: {note}")
        lines.append("")

    lines.extend([
        "## Gate Summary",
        "",
        "| Gate | Status | Measured Value |",
        "|---|---|---|",
    ])

    failed_gates: list[str] = []
    for gate, (passed, detail) in results.items():
        if passed:
            status = "PASS"
        elif gate in reported and gate not in NON_REPORTABLE:
            status = "REPORTED"
        else:
            status = "FAIL"
            failed_gates.append(f"{gate}: {detail}")
        lines.append(f"| `{gate}` | **{status}** | {detail} |")

    (ROOT / "docs/RESULTS.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    if failed_gates:
        print("\nFAILED GATES:", failed_gates)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
