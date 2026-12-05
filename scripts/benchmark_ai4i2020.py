"""Independent cross-dataset validation on UCI AI4I 2020 Predictive Maintenance (10,000 rows)."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import f1_score
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sensefusion.data.features import MODALITY_FEATURES
from sensefusion.models.classifier import ModalityMaskedClassifier
from sensefusion.models.reconstructor import CrossModalReconstructor, KNNBaseline, MeanBaseline

# Temporarily map AI4I 2020's 5 physical sensors into MODALITY_FEATURES-style groups
AI4I_MODALITIES = ("air_temp", "proc_temp", "speed", "torque")
AI4I_FEATURES = {
    "air_temp": ["Air temperature [K]"],
    "proc_temp": ["Process temperature [K]"],
    "speed": ["Rotational speed [rpm]"],
    "torque": ["Torque [Nm]"],
}


def main() -> None:
    df = pd.read_csv(ROOT / "data/external/ai4i2020.csv")

    def _label(row: pd.Series) -> str:
        for c in ("HDF", "PWF", "OSF", "TWF"):
            if int(row[c]) == 1:
                return c
        return "Normal"

    df["fault_class"] = df.apply(_label, axis=1)

    # Temporarily register AI4I_FEATURES in MODALITY_FEATURES for clean reuse
    orig = dict(MODALITY_FEATURES)
    MODALITY_FEATURES.update(AI4I_FEATURES)
    try:
        train_df, rest_df = train_test_split(df, test_size=0.45, stratify=df["fault_class"], random_state=42)
        cal_df, test_df = train_test_split(rest_df, test_size=0.55, stratify=rest_df["fault_class"], random_state=42)

        mean_bl = MeanBaseline(AI4I_MODALITIES).fit(train_df)
        knn_bl = KNNBaseline(AI4I_MODALITIES).fit(train_df)
        recon = CrossModalReconstructor(AI4I_MODALITIES).fit(train_df).calibrate(cal_df)
        clf = ModalityMaskedClassifier(AI4I_MODALITIES).fit(train_df)

        all_f1 = f1_score(test_df["fault_class"], clf.predict_df(test_df, AI4I_MODALITIES), average="macro")
        print(f"UCI AI4I 2020 (n={len(df)}, train={len(train_df)}, cal={len(cal_df)}, test={len(test_df)})")
        print(f"All-Sensors Macro F1 (5 classes): {all_f1:.3f}\n")

        covs = []
        for mod in AI4I_MODALITIES:
            cols = AI4I_FEATURES[mod]
            std = max(float(train_df[cols[0]].std()), 1e-6)
            yt = test_df[cols].to_numpy()
            pm = mean_bl.predict_df(test_df, (mod,))[cols].to_numpy()
            pk = knn_bl.predict_df(test_df, (mod,))[cols].to_numpy()
            pr = recon.predict_df(test_df, (mod,))[cols].to_numpy()

            e_m = float(np.mean(np.abs(yt - pm) / std))
            e_k = float(np.mean(np.abs(yt - pk) / std))
            e_r = float(np.mean(np.abs(yt - pr) / std))

            sample_t = test_df.iloc[::10]
            mod_cov = []
            for _, row in sample_t.iterrows():
                obs = {c: float(row[c]) for m in AI4I_MODALITIES if m != mod for c in AI4I_FEATURES[m]}
                res = recon.reconstruct_window(obs, (mod,))
                mod_cov.append(float(res[cols[0]].lower <= row[cols[0]] <= res[cols[0]].upper))
            cov_m = float(np.mean(mod_cov))
            covs.extend(mod_cov)

            avail = [m for m in AI4I_MODALITIES if m != mod]
            f1_m = f1_score(test_df["fault_class"], clf.predict_df(mean_bl.predict_df(test_df, (mod,)), avail), average="macro")
            f1_r = f1_score(test_df["fault_class"], clf.predict_df(recon.predict_df(test_df, (mod,)), avail), average="macro")

            print(
                f"  Outage={mod:10s} | Mean nMAE={e_m:.3f}, KNN={e_k:.3f}, Recon={e_r:.3f} "
                f"| 90% Cov={cov_m:.1%} | MeanF1={f1_m:.3f} -> ReconF1={f1_r:.3f}"
            )
        print(f"\nOverall 90% Conformal Coverage on AI4I 2020: {np.mean(covs):.1%}")
    finally:
        MODALITY_FEATURES.clear()
        MODALITY_FEATURES.update(orig)


if __name__ == "__main__":
    main()
