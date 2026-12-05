"""Baselines and gradient-boosted quantile reconstructors with split conformal intervals."""

from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations
from typing import Iterable

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.neighbors import KNeighborsRegressor
from sklearn.preprocessing import StandardScaler

from sensefusion.data.features import MODALITY_FEATURES


@dataclass(frozen=True)
class ReconstructedFeature:
    """A single reconstructed feature value with conformal bounds and explicit provenance."""

    feature: str
    value: float
    lower: float
    upper: float
    tag: str  # "INFERRED" or "UNAVAILABLE"


def _feature_cols(modalities: Iterable[str]) -> list[str]:
    cols: list[str] = []
    for m in modalities:
        cols.extend(MODALITY_FEATURES[m])
    return cols


class MeanBaseline:
    """Imputes missing modality features with training-set means."""

    def __init__(self, modalities: tuple[str, ...]) -> None:
        self.modalities = tuple(modalities)
        self.means_: dict[str, float] = {}

    def fit(self, train_df: pd.DataFrame) -> "MeanBaseline":
        for c in _feature_cols(self.modalities):
            self.means_[c] = float(train_df[c].mean())
        return self

    def predict_df(self, df: pd.DataFrame, missing_modalities: tuple[str, ...]) -> pd.DataFrame:
        out = df.copy()
        for c in _feature_cols(missing_modalities):
            out[c] = self.means_[c]
        return out


class LastValueBaseline:
    """Imputes missing modality features with previous window value (or train mean at start)."""

    def __init__(self, modalities: tuple[str, ...]) -> None:
        self.modalities = tuple(modalities)
        self.means_: dict[str, float] = {}

    def fit(self, train_df: pd.DataFrame) -> "LastValueBaseline":
        for c in _feature_cols(self.modalities):
            self.means_[c] = float(train_df[c].mean())
        return self

    def predict_df(self, df: pd.DataFrame, missing_modalities: tuple[str, ...]) -> pd.DataFrame:
        out = df.copy()
        for c in _feature_cols(missing_modalities):
            shifted = out[c].shift(1).fillna(self.means_[c])
            out[c] = shifted
        return out


class KNNBaseline:
    """k-Nearest-Neighbors cross-modal baseline trained per outage mask."""

    def __init__(self, modalities: tuple[str, ...], n_neighbors: int = 5) -> None:
        self.modalities = tuple(modalities)
        self.n_neighbors = n_neighbors
        self._models: dict[tuple[str, ...], tuple[StandardScaler, KNeighborsRegressor, list[str], list[str]]] = {}

    def fit(self, train_df: pd.DataFrame) -> "KNNBaseline":
        self._models = {}
        for k in (1, 2):
            if k >= len(self.modalities):
                continue
            for missing in combinations(self.modalities, k):
                mask_key = tuple(sorted(missing))
                obs_mods = [m for m in self.modalities if m not in mask_key]
                x_cols = _feature_cols(obs_mods)
                y_cols = _feature_cols(mask_key)
                scaler = StandardScaler().fit(train_df[x_cols].to_numpy())
                x_tr = scaler.transform(train_df[x_cols].to_numpy())
                y_tr = train_df[y_cols].to_numpy()
                knn = KNeighborsRegressor(n_neighbors=min(self.n_neighbors, len(train_df))).fit(x_tr, y_tr)
                self._models[mask_key] = (scaler, knn, x_cols, y_cols)
        return self

    def predict_df(self, df: pd.DataFrame, missing_modalities: tuple[str, ...]) -> pd.DataFrame:
        mask_key = tuple(sorted(missing_modalities))
        scaler, knn, x_cols, y_cols = self._models[mask_key]
        out = df.copy()
        preds = knn.predict(scaler.transform(df[x_cols].to_numpy()))
        for idx, c in enumerate(y_cols):
            out[c] = preds[:, idx]
        return out


class CrossModalReconstructor:
    """Gradient-boosted quantile regressors + split conformal calibration for 1- and 2-sensor outages."""

    def __init__(self, modalities: tuple[str, ...], alpha: float = 0.10, random_state: int = 42) -> None:
        self.modalities = tuple(modalities)
        self.alpha = alpha
        self.random_state = random_state
        self._models: dict[tuple[str, ...], dict[str, dict[float, GradientBoostingRegressor]]] = {}
        self._x_cols: dict[tuple[str, ...], list[str]] = {}
        self._conformal_q: dict[tuple[str, ...], dict[str, float]] = {}
        self._feature_stds: dict[str, float] = {}
        self._mask_norm_widths: dict[tuple[str, ...], float] = {}

    def fit(self, train_df: pd.DataFrame) -> "CrossModalReconstructor":
        self._models = {}
        self._x_cols = {}
        self._conformal_q = {}
        self._mask_norm_widths = {}
        self._feature_stds = {
            c: max(float(train_df[c].std()), 1e-6) for c in _feature_cols(self.modalities)
        }
        for k in (1, 2):
            if k >= len(self.modalities):
                continue
            for missing in combinations(self.modalities, k):
                mask_key = tuple(sorted(missing))
                obs_mods = [m for m in self.modalities if m not in mask_key]
                x_cols = _feature_cols(obs_mods)
                y_cols = _feature_cols(mask_key)
                self._x_cols[mask_key] = x_cols
                x_tr = train_df[x_cols].to_numpy()
                self._models[mask_key] = {}
                for target in y_cols:
                    y_tr = train_df[target].to_numpy()
                    q_models: dict[float, GradientBoostingRegressor] = {}
                    for q in (0.05, 0.50, 0.95):
                        reg = GradientBoostingRegressor(
                            loss="quantile",
                            alpha=q,
                            n_estimators=80,
                            max_depth=3,
                            learning_rate=0.1,
                            random_state=self.random_state,
                        )
                        reg.fit(x_tr, y_tr)
                        q_models[q] = reg
                    self._models[mask_key][target] = q_models
        return self

    def calibrate(self, cal_df: pd.DataFrame) -> "CrossModalReconstructor":
        """Compute finite-sample split CQR corrections strictly on calibration data."""
        n = len(cal_df)
        req_rank = int(np.ceil((n + 1) * (1.0 - self.alpha)))
        if req_rank > n or n == 0:
            raise ValueError(
                f"Calibration set too small (n={n}) for alpha={self.alpha}: required rank {req_rank} > {n}."
            )
        self._conformal_q = {}
        self._mask_norm_widths = {}
        q_level = float(req_rank / n)

        for mask_key, target_map in self._models.items():
            x_cols = self._x_cols[mask_key]
            x_cal = cal_df[x_cols].to_numpy()
            self._conformal_q[mask_key] = {}
            norm_widths: list[float] = []

            for target, q_models in target_map.items():
                y_cal = cal_df[target].to_numpy()
                q_lo = q_models[0.05].predict(x_cal)
                q_hi = q_models[0.95].predict(x_cal)
                lo_c = np.minimum(q_lo, q_hi)
                hi_c = np.maximum(q_lo, q_hi)
                scores = np.maximum(lo_c - y_cal, y_cal - hi_c)
                q_corr = float(np.quantile(scores, q_level, method="higher"))
                self._conformal_q[mask_key][target] = q_corr
                widths = (hi_c + q_corr) - (lo_c - q_corr)
                norm_widths.append(float(np.mean(widths) / self._feature_stds[target]))

            self._mask_norm_widths[mask_key] = float(np.mean(norm_widths)) if norm_widths else 0.0
        return self

    def predict_df(self, df: pd.DataFrame, missing_modalities: tuple[str, ...]) -> pd.DataFrame:
        mask_key = tuple(sorted(missing_modalities))
        x_cols = self._x_cols[mask_key]
        x_mat = df[x_cols].to_numpy()
        out = df.copy()
        for target, q_models in self._models[mask_key].items():
            out[target] = q_models[0.50].predict(x_mat)
        return out

    def reconstruct_window(
        self,
        observed_features: dict[str, float],
        missing_modalities: tuple[str, ...],
    ) -> dict[str, ReconstructedFeature]:
        """Reconstruct missing modality features for a single window with conformal bounds."""
        if not self._conformal_q:
            raise RuntimeError("CrossModalReconstructor must be calibrated via .calibrate(cal_df) before reconstructing intervals.")
        mask_key = tuple(sorted(missing_modalities))
        if mask_key not in self._models:
            return {
                c: ReconstructedFeature(c, float("nan"), float("nan"), float("nan"), "UNAVAILABLE")
                for c in _feature_cols(missing_modalities)
            }

        x_cols = self._x_cols[mask_key]
        x_row = np.array([[observed_features[c] for c in x_cols]], dtype=np.float64)
        out: dict[str, ReconstructedFeature] = {}
        for target, q_models in self._models[mask_key].items():
            med = float(q_models[0.50].predict(x_row)[0])
            lo_raw = float(q_models[0.05].predict(x_row)[0])
            hi_raw = float(q_models[0.95].predict(x_row)[0])
            lo_base, hi_base = min(lo_raw, med, hi_raw), max(lo_raw, med, hi_raw)
            q_corr = self._conformal_q.get(mask_key, {}).get(target, 0.0)
            lower = min(med, lo_base - q_corr)
            upper = max(med, hi_base + q_corr)
            out[target] = ReconstructedFeature(
                feature=target,
                value=med,
                lower=lower,
                upper=upper,
                tag="INFERRED",
            )
        return out

    def mask_uncertainty(self, missing_modalities: tuple[str, ...]) -> float:
        """Return calibration-estimated normalized uncertainty width for an outage mask."""
        mask_key = tuple(sorted(missing_modalities))
        return self._mask_norm_widths.get(mask_key, float("inf"))
