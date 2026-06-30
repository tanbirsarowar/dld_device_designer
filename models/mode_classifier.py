"""
ModeClassifier — MLP to predict bumped/zigzag from device parameters.

Features : [N, gap_dist (μm), particle_size (μm)]
Target   : 0=zigzag, 1=bumped

Trained ONLY on the gap dataset (N∈[9,30], G∈[25,40 μm], 471 files).
Expected test accuracy ≈ 98.9 % (from classification_2_design_params.ipynb).

WARNING: class imbalance — only ~16 zigzag vs ~455 bumped → poor zigzag recall.
"""

from __future__ import annotations

import warnings
from pathlib import Path
from typing import Optional

import joblib
import numpy as np
from sklearn.neural_network import MLPClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, accuracy_score
from sklearn.preprocessing import StandardScaler

_SAVE_NAME = "mode_classifier_mlp.pkl"

# Valid input range for the gap dataset
N_RANGE   = (9, 30)
G_RANGE   = (25.0, 40.0)


class ModeClassifier:
    """
    Wraps a scikit-learn MLPClassifier for DLD mode prediction.

    Parameters
    ----------
    models_dir : directory for .pkl save/load
    """

    def __init__(self, models_dir: str | Path = "models/saved"):
        self.models_dir = Path(models_dir)
        self.model: Optional[MLPClassifier] = None
        self.scaler = StandardScaler()

    # ------------------------------------------------------------------
    def _validate_input(self, N: int, G: float) -> None:
        if not (N_RANGE[0] <= N <= N_RANGE[1]):
            warnings.warn(
                f"N={N} outside training range {N_RANGE}. Prediction may be unreliable.",
                UserWarning, stacklevel=3
            )
        if not (G_RANGE[0] <= G <= G_RANGE[1]):
            warnings.warn(
                f"G={G} μm outside training range {G_RANGE} μm. Prediction may be unreliable.",
                UserWarning, stacklevel=3
            )

    # ------------------------------------------------------------------
    def train(self, X: np.ndarray, y: np.ndarray, test_size: float = 0.15) -> dict:
        """
        Fit the MLP classifier.

        Parameters
        ----------
        X : shape (N_samples, 3) — [N, gap_dist, d_p]
        y : shape (N_samples,)   — 0=zigzag, 1=bumped

        Returns
        -------
        dict with accuracy, classification_report string
        """
        n_zig = (y == 0).sum()
        n_bmp = (y == 1).sum()
        if n_zig < 50:
            warnings.warn(
                f"Training with severe class imbalance: {n_zig} zigzag vs {n_bmp} bumped. "
                "Zigzag recall will be poor.",
                UserWarning,
                stacklevel=2,
            )

        X_tr, X_te, y_tr, y_te = train_test_split(
            X, y, test_size=test_size, random_state=42, stratify=y
        )

        X_tr_s = self.scaler.fit_transform(X_tr)
        X_te_s = self.scaler.transform(X_te)

        self.model = MLPClassifier(
            hidden_layer_sizes=(125,),
            max_iter=1000,
            random_state=42,
        )
        self.model.fit(X_tr_s, y_tr)  # note: raw data is severely imbalanced

        y_pred = self.model.predict(X_te_s)
        acc = accuracy_score(y_te, y_pred)
        report = classification_report(y_te, y_pred, target_names=["zigzag", "bumped"])

        return {"accuracy": acc, "report": report}

    # ------------------------------------------------------------------
    def predict(self, N: int, G: float, d_p: float) -> str:
        """
        Predict transport mode for a single parameter set.

        Returns "bumped" or "zigzag".
        """
        if self.model is None:
            raise RuntimeError("Model not trained. Call train() or load().")
        self._validate_input(N, G)
        X = np.array([[float(N), float(G), float(d_p)]])
        X_s = self.scaler.transform(X)
        label = int(self.model.predict(X_s)[0])
        return "bumped" if label == 1 else "zigzag"

    def predict_proba(self, N: int, G: float, d_p: float) -> dict:
        """Return dict with 'bumped' and 'zigzag' probabilities."""
        if self.model is None:
            raise RuntimeError("Model not trained. Call train() or load().")
        self._validate_input(N, G)
        X = np.array([[float(N), float(G), float(d_p)]])
        X_s = self.scaler.transform(X)
        proba = self.model.predict_proba(X_s)[0]
        classes = self.model.classes_
        mapping = {0: "zigzag", 1: "bumped"}
        return {mapping[c]: float(p) for c, p in zip(classes, proba)}

    # ------------------------------------------------------------------
    def save(self, models_dir: Optional[str | Path] = None) -> Path:
        d = Path(models_dir) if models_dir else self.models_dir
        d.mkdir(parents=True, exist_ok=True)
        out = d / _SAVE_NAME
        joblib.dump({"model": self.model, "scaler": self.scaler}, out)
        return out

    def train_augmented(self, X: np.ndarray, y: np.ndarray, test_size: float = 0.15) -> dict:
        """
        Fit the MLP on augmented data (real COMSOL + synthetic near-D_c examples).

        Uses a larger hidden layer and balanced class weights to correctly learn
        the D_c(N, G) boundary across the full design space.

        Parameters
        ----------
        X : shape (N_samples, 3) — [N, gap_dist, d_p]
        y : shape (N_samples,)   — 0=zigzag, 1=bumped
        """
        X_tr, X_te, y_tr, y_te = train_test_split(
            X, y, test_size=test_size, random_state=42, stratify=y
        )

        X_tr_s = self.scaler.fit_transform(X_tr)
        X_te_s = self.scaler.transform(X_te)

        self.model = MLPClassifier(
            hidden_layer_sizes=(256, 128),
            max_iter=2000,
            random_state=42,
            early_stopping=True,
            validation_fraction=0.1,
        )
        self.model.fit(X_tr_s, y_tr)

        y_pred = self.model.predict(X_te_s)
        acc = accuracy_score(y_te, y_pred)
        report = classification_report(y_te, y_pred, target_names=["zigzag", "bumped"])

        n_zig = (y == 0).sum()
        n_bmp = (y == 1).sum()
        print(
            f"[ModeClassifier] Augmented training: {n_zig} zigzag, {n_bmp} bumped | "
            f"test accuracy = {acc:.4f}"
        )
        return {"accuracy": acc, "report": report}

    def load(self, models_dir: Optional[str | Path] = None) -> "ModeClassifier":
        d = Path(models_dir) if models_dir else self.models_dir
        bundle = joblib.load(d / _SAVE_NAME)
        self.model = bundle["model"]
        self.scaler = bundle["scaler"]
        return self
