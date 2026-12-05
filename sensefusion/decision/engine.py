"""Decision engine: safe action advice, repair priority, probation recovery, and trust receipts."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Iterable

import numpy as np

from sensefusion.models.reconstructor import CrossModalReconstructor, ReconstructedFeature


def advise_action(
    predicted_class: str,
    confidence: float,
    abstain: bool,
    abstain_reason: str,
    healthy_modalities: Iterable[str],
    all_modalities: Iterable[str],
) -> dict[str, Any]:
    """Generate rule-based maintenance advice (explicitly labelled as advice, not a command)."""
    healthy = tuple(healthy_modalities)
    total = len(tuple(all_modalities))

    if abstain:
        action = "Stop and check"
        reason = f"Abstained: {abstain_reason}. Remaining sensors cannot safely support diagnosis."
    elif predicted_class != "Normal" and confidence >= 0.75:
        action = "Stop and check"
        reason = f"High-confidence {predicted_class} signature ({confidence:.0%}) detected."
    elif predicted_class != "Normal" or len(healthy) < total:
        action = "Inspect"
        reason = (
            f"Predicted {predicted_class} ({confidence:.0%}) with {len(healthy)}/{total} healthy sensors."
        )
    else:
        action = "Continue"
        reason = f"Machine Normal ({confidence:.0%}) with all {total}/{total} sensors healthy."

    return {"action": action, "reason": reason, "is_advice": True}


def rank_repair_priority(
    failed_modalities: Iterable[str],
    reconstructor: CrossModalReconstructor,
    all_modalities: Iterable[str],
) -> list[dict[str, Any]]:
    """Rank failed sensors by calibration-estimated uncertainty reduction upon restoration."""
    failed = tuple(sorted(set(failed_modalities)))
    if not failed:
        return []

    all_mods = set(all_modalities)
    current_unc = reconstructor.mask_uncertainty(failed)
    if not np.isfinite(current_unc):
        current_unc = 10.0

    scored: list[dict[str, Any]] = []
    for mod in failed:
        remaining_failed = tuple(sorted(m for m in failed if m != mod))
        after_unc = 0.0 if not remaining_failed else reconstructor.mask_uncertainty(remaining_failed)
        if not np.isfinite(after_unc):
            after_unc = 10.0
        reduction = max(0.0, float(current_unc - after_unc))
        scored.append({"modality": mod, "uncertainty_reduction": round(reduction, 4)})

    scored.sort(key=lambda item: (-item["uncertainty_reduction"], item["modality"]))
    for idx, item in enumerate(scored, start=1):
        item["rank"] = idx
    return scored


class RecoveryTracker:
    """Tracks returning sensors through N consecutive healthy probation windows."""

    def __init__(self, probation_windows: int = 3) -> None:
        self.probation_windows = max(1, probation_windows)
        self._state: dict[str, str] = {}
        self._healthy_streak: dict[str, int] = {}

    def update(self, is_healthy_by_modality: dict[str, bool]) -> dict[str, str]:
        """Update per-modality recovery states ('HEALTHY', 'PROBATION', 'FAILED')."""
        for mod, ok in is_healthy_by_modality.items():
            prev = self._state.get(mod, "HEALTHY")
            if not ok:
                self._state[mod] = "FAILED"
                self._healthy_streak[mod] = 0
            else:
                if prev in ("FAILED", "PROBATION"):
                    streak = self._healthy_streak.get(mod, 0) + 1
                    self._healthy_streak[mod] = streak
                    if streak >= self.probation_windows:
                        self._state[mod] = "HEALTHY"
                    else:
                        self._state[mod] = "PROBATION"
                else:
                    self._state[mod] = "HEALTHY"
                    self._healthy_streak[mod] = self.probation_windows
        return dict(self._state)

    def probation_progress(self, modality: str) -> tuple[int, int]:
        """Return (current_healthy_streak, required_probation_windows)."""
        return self._healthy_streak.get(modality, 0), self.probation_windows


def build_trust_receipt(
    window_idx: int,
    sensor_states: dict[str, str],
    observed_features: dict[str, float],
    reconstructed_features: dict[str, ReconstructedFeature],
    prediction: str,
    confidence: float,
    abstained: bool,
    advice: dict[str, Any],
    repair_priority: list[dict[str, Any]],
) -> dict[str, Any]:
    """Build a JSON-serializable provenance receipt for a single decision window."""
    observed_block = {
        k: {"value": round(float(v), 6), "tag": "OBSERVED"}
        for k, v in observed_features.items()
    }
    inferred_block: dict[str, Any] = {}
    unavailable_block: dict[str, Any] = {}
    inferred_tagged_observed = sum(1 for k in reconstructed_features if k in observed_features) + sum(
        1 for rec in reconstructed_features.values() if rec.tag == "OBSERVED"
    )

    for k, rec in reconstructed_features.items():
        if rec.tag == "INFERRED":
            inferred_block[k] = {
                "value": round(float(rec.value), 6),
                "lower": round(float(rec.lower), 6),
                "upper": round(float(rec.upper), 6),
                "tag": rec.tag,
            }
        else:
            unavailable_block[k] = {"tag": rec.tag}

    return {
        "window_idx": int(window_idx),
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "sensor_states": dict(sensor_states),
        "observed": observed_block,
        "inferred": inferred_block,
        "unavailable": unavailable_block,
        "prediction": {
            "fault_class": prediction,
            "confidence": round(float(confidence), 4),
            "abstained": bool(abstained),
        },
        "advice": dict(advice),
        "repair_priority": list(repair_priority),
        "provenance_check": {
            "observed_count": len(observed_block),
            "inferred_count": len(inferred_block),
            "unavailable_count": len(unavailable_block),
            "inferred_tagged_observed": inferred_tagged_observed,
        },
    }
