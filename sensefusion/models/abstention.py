"""Calibration-driven abstention policy when remaining sensors cannot support a decision."""

from __future__ import annotations

from typing import Iterable

import numpy as np
import pandas as pd

from sensefusion.models.reconstructor import CrossModalReconstructor, ReconstructedFeature


class AbstentionPolicy:
    """Decides when uncertainty is too high to issue a machine-state prediction."""

    def __init__(self, min_healthy_modalities: int = 2, max_norm_width_multiplier: float = 2.0) -> None:
        self.min_healthy_modalities = min_healthy_modalities
        self.max_norm_width_multiplier = max_norm_width_multiplier
        self.max_norm_width_: float = 5.0
        self._feature_stds: dict[str, float] = {}

    def fit(self, reconstructor: CrossModalReconstructor, cal_df: pd.DataFrame) -> "AbstentionPolicy":
        """Set abstention width threshold from single-sensor outage calibration widths."""
        self._feature_stds = dict(reconstructor._feature_stds)
        single_widths = [
            reconstructor.mask_uncertainty((m,))
            for m in reconstructor.modalities
            if np.isfinite(reconstructor.mask_uncertainty((m,)))
        ]
        base = float(np.max(single_widths)) if single_widths else 2.5
        self.max_norm_width_ = max(1.0, base * self.max_norm_width_multiplier)
        return self

    def should_abstain(
        self,
        healthy_modalities: Iterable[str],
        reliability_scores: dict[str, float],
        reconstructed: dict[str, ReconstructedFeature] | None = None,
    ) -> tuple[bool, str]:
        """Return (abstain, reason) for the current window."""
        healthy = tuple(healthy_modalities)
        if len(healthy) < self.min_healthy_modalities:
            return True, f"Insufficient healthy sensors ({len(healthy)} < {self.min_healthy_modalities})"

        mean_rel = float(np.mean([reliability_scores.get(m, 0.0) for m in healthy]))
        if mean_rel < 0.4:
            return True, f"Remaining sensor reliability too low ({mean_rel:.2f} < 0.40)"

        if reconstructed:
            norm_widths = [
                (r.upper - r.lower) / max(self._feature_stds.get(r.feature, 1.0), 1e-6)
                for r in reconstructed.values()
                if r.tag == "INFERRED" and np.isfinite(r.upper - r.lower)
            ]
            if norm_widths and float(np.mean(norm_widths)) > self.max_norm_width_:
                return True, f"Conformal interval width ({np.mean(norm_widths):.2f}x) exceeds threshold"

        return False, "Supported"
