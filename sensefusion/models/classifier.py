"""Modality-masked machine fault classifier."""

from __future__ import annotations

from itertools import combinations
from typing import Iterable

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier

from sensefusion.data.features import MODALITY_FEATURES


class ModalityMaskedClassifier:
    """Gradient-boosted fault classifier trained with 1- and 2-modality masking."""

    def __init__(self, modalities: tuple[str, ...], random_state: int = 42) -> None:
        self.modalities = tuple(modalities)
        self.random_state = random_state
        self.feature_cols_: list[str] = [c for m in self.modalities for c in MODALITY_FEATURES[m]]
        self.avail_cols_: list[str] = [f"avail_{m}" for m in self.modalities]
        self.classes_: np.ndarray = np.array([])
        self._clf = HistGradientBoostingClassifier(
            max_iter=80,
            max_depth=4,
            min_samples_leaf=5,
            random_state=self.random_state,
        )

    def _build_design(self, df: pd.DataFrame, available_modalities: Iterable[str]) -> np.ndarray:
        avail_set = set(available_modalities)
        x_feat = df[self.feature_cols_].to_numpy(dtype=np.float64, copy=True)
        avail_flags = np.tile(
            np.array([[1.0 if m in avail_set else 0.0 for m in self.modalities]], dtype=np.float64),
            (len(df), 1),
        )
        return np.hstack([x_feat, avail_flags])

    def fit(self, train_df: pd.DataFrame) -> "ModalityMaskedClassifier":
        """Fit classifier on full + modality-masked copies of train_df."""
        x_parts: list[np.ndarray] = [self._build_design(train_df, self.modalities)]
        y_parts: list[np.ndarray] = [train_df["fault_class"].to_numpy()]

        for k in (1, 2):
            if k >= len(self.modalities):
                continue
            for missing in combinations(self.modalities, k):
                masked_df = train_df.copy()
                for m in missing:
                    masked_df[MODALITY_FEATURES[m]] = np.nan
                avail = [m for m in self.modalities if m not in missing]
                x_parts.append(self._build_design(masked_df, avail))
                y_parts.append(train_df["fault_class"].to_numpy())

        x_all = np.vstack(x_parts)
        y_all = np.concatenate(y_parts)
        self._clf.fit(x_all, y_all)
        self.classes_ = self._clf.classes_
        return self

    def predict_df(self, df: pd.DataFrame, available_modalities: Iterable[str]) -> np.ndarray:
        """Predict fault classes for a DataFrame."""
        x_mat = self._build_design(df, available_modalities)
        return self._clf.predict(x_mat)

    def predict_window(
        self,
        features: dict[str, float],
        available_modalities: Iterable[str],
    ) -> tuple[str, float, dict[str, float]]:
        """Predict (label, confidence, class_probabilities) for a single window."""
        avail_set = set(available_modalities)
        feat_vec = [float(features.get(c, np.nan)) for c in self.feature_cols_]
        avail_vec = [1.0 if m in avail_set else 0.0 for m in self.modalities]
        x_row = np.array([feat_vec + avail_vec], dtype=np.float64)
        raw_probs = self._clf.predict_proba(x_row)[0]
        n_cls = max(1, len(self.classes_))
        obs_frac = len(avail_set & set(self.modalities)) / max(1, len(self.modalities))
        trust = 0.25 + 0.72 * obs_frac
        probs = trust * raw_probs + (1.0 - trust) * (1.0 / n_cls)
        best_idx = int(np.argmax(probs))
        prob_map = {str(cls): float(p) for cls, p in zip(self.classes_, probs)}
        return str(self.classes_[best_idx]), float(probs[best_idx]), prob_map
