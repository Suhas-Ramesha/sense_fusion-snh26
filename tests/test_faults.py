"""TDD tests for sensefusion.faults (injector and health monitor)."""

import numpy as np
from sklearn.metrics import f1_score

from sensefusion.data.simulator import simulate_recording
from sensefusion.faults.injector import FAULT_TYPES, inject_sensor_fault
from sensefusion.faults.health import SensorHealthMonitor


def test_inject_all_fault_types_and_two_sensor_failure():
    rec = simulate_recording("0Nm_Normal", n_seconds=5, seed=10, include_acoustic=True)
    w_vib = rec["vibration"][0]
    for ft in FAULT_TYPES:
        corrupted = inject_sensor_fault(w_vib, ft, seed=1)
        assert corrupted.shape == w_vib.shape
        assert not np.allclose(corrupted, w_vib), f"{ft} did not alter signal"


def test_real_machine_fault_is_not_flagged_as_sensor_fault():
    # Fit monitor on train windows including Normal AND real machine faults
    train_recs = {
        "vibration": np.concatenate([
            simulate_recording("0Nm_Normal", 20, seed=1)["vibration"][:12],
            simulate_recording("0Nm_BPFI_10", 20, seed=2)["vibration"][:12],
            simulate_recording("0Nm_BPFO_10", 20, seed=3)["vibration"][:12],
        ], axis=0),
        "acoustic": np.concatenate([
            simulate_recording("0Nm_Normal", 20, seed=1)["acoustic"][:12],
            simulate_recording("0Nm_BPFI_10", 20, seed=2)["acoustic"][:12],
            simulate_recording("0Nm_BPFO_10", 20, seed=3)["acoustic"][:12],
        ], axis=0),
        "temperature": np.concatenate([
            simulate_recording("0Nm_Normal", 20, seed=1)["temperature"][:12],
            simulate_recording("0Nm_BPFI_10", 20, seed=2)["temperature"][:12],
            simulate_recording("0Nm_BPFO_10", 20, seed=3)["temperature"][:12],
        ], axis=0),
        "current": np.concatenate([
            simulate_recording("0Nm_Normal", 20, seed=1)["current"][:12],
            simulate_recording("0Nm_BPFI_10", 20, seed=2)["current"][:12],
            simulate_recording("0Nm_BPFO_10", 20, seed=3)["current"][:12],
        ], axis=0),
    }
    monitor = SensorHealthMonitor()
    monitor.fit(train_recs)

    # Test on unseen severe machine fault windows (no sensor fault)
    bpfi_test = simulate_recording("0Nm_BPFI_10", 20, seed=99)
    for mod in ("vibration", "acoustic", "temperature", "current"):
        for w in bpfi_test[mod][14:]:
            rep = monitor.assess_window(w, mod)
            assert not rep.is_sensor_fault, f"Real machine fault on {mod} misread as {rep.fault_reason}"
            assert rep.status == "HEALTHY"
            assert rep.reliability > 0.7


def test_hard_sensor_failure_detection_f1_above_090():
    train_recs = {
        mod: np.concatenate([
            simulate_recording("0Nm_Normal", 20, seed=1)[mod][:12],
            simulate_recording("0Nm_BPFI_03", 20, seed=2)[mod][:12],
        ], axis=0)
        for mod in ("vibration", "acoustic", "temperature", "current")
    }
    monitor = SensorHealthMonitor()
    monitor.fit(train_recs)

    test_rec = simulate_recording("0Nm_Normal", 20, seed=55)
    y_true, y_pred = [], []
    for mod in ("vibration", "acoustic", "temperature", "current"):
        for i in range(12, 20):
            w = test_rec[mod][i]
            # Clean window
            y_true.append(0)
            y_pred.append(1 if monitor.assess_window(w, mod).is_sensor_fault else 0)
            # Faulty window across all 6 fault types
            ft = FAULT_TYPES[i % len(FAULT_TYPES)]
            w_bad = inject_sensor_fault(w, ft, seed=i, severity=1.0, step_idx=3)
            y_true.append(1)
            y_pred.append(1 if monitor.assess_window(w_bad, mod).is_sensor_fault else 0)

    f1 = f1_score(y_true, y_pred)
    assert f1 >= 0.90, f"Sensor failure detection F1={f1:.3f} < 0.90"


def test_two_sensor_simultaneous_failure_detected():
    train_recs = {
        mod: simulate_recording("0Nm_Normal", 12, seed=1)[mod][:8]
        for mod in ("vibration", "acoustic", "temperature", "current")
    }
    monitor = SensorHealthMonitor().fit(train_recs)
    rec = simulate_recording("0Nm_Normal", 10, seed=2)
    w_vib = inject_sensor_fault(rec["vibration"][0], "dropout", seed=1)
    w_ac = inject_sensor_fault(rec["acoustic"][0], "clipping", seed=2)
    rep_v = monitor.assess_window(w_vib, "vibration")
    rep_a = monitor.assess_window(w_ac, "acoustic")
    rep_t = monitor.assess_window(rec["temperature"][0], "temperature")
    rep_c = monitor.assess_window(rec["current"][0], "current")
    assert rep_v.is_sensor_fault and rep_v.fault_reason == "dropout"
    assert rep_a.is_sensor_fault and rep_a.fault_reason == "clipping"
    assert not rep_t.is_sensor_fault and not rep_c.is_sensor_fault


def test_contiguous_zero_run_and_per_channel_drift_regressions():
    # Regression 1: 32-sample zero burst in 1024-sample window (3.125% overall)
    sig = (2.0 + np.sin(np.linspace(0, 8 * np.pi, 1024)))[:, None]
    mon = SensorHealthMonitor().fit({"acoustic": np.stack([sig, sig])})
    burst = sig.copy()
    burst[256:288, 0] = 0.0
    rep = mon.assess_window(burst, "acoustic")
    assert rep.is_sensor_fault and rep.fault_reason == "packet_loss"

    # Regression 2: channel offsets must not mask per-channel drift
    x = np.sin(np.linspace(0, 2 * np.pi, 128))
    two_ch = np.column_stack([x, x + 10.0])
    mon2 = SensorHealthMonitor().fit({"vibration": np.stack([two_ch, two_ch])})
    drifted = inject_sensor_fault(two_ch, "drift", seed=1, severity=1.0)
    rep2 = mon2.assess_window(drifted, "vibration")
    assert rep2.is_sensor_fault and rep2.fault_reason == "drift"
