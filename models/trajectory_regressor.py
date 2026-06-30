"""
TrajectoryRegressor — Random Forest to predict y-position along a DLD trajectory.

Features : [x_position (μm), N (period number), particle_size (μm)]
Target   : y_position (μm)

Hyperparameters from DLD_trajectory_and_critical_diameter_analysis_FIXED3.ipynb:
  n_estimators=100, max_depth=20, min_samples_split=10, min_samples_leaf=5

Convention: x_end = 90 * N  (μm)
"""

from __future__ import annotations

import warnings
from pathlib import Path
from typing import Optional, Tuple, Dict, Any

import joblib
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import r2_score, mean_squared_error

_SAVE_NAME = "trajectory_rf.pkl"
_PS_WARN_ABOVE = 14.0   # training data max; CTCs up to 17 μm extrapolate


class TrajectoryRegressor:
    """
    Wraps a RandomForestRegressor for DLD y-trajectory prediction.

    Parameters
    ----------
    models_dir : directory for .pkl save/load
    """

    def __init__(self, models_dir: str | Path = "models/saved"):
        self.models_dir = Path(models_dir)
        self.model: Optional[RandomForestRegressor] = None
        self.y_range_global: float = 1.0  # for mode classification ratio

    # ------------------------------------------------------------------
    def train(self, X: np.ndarray, y: np.ndarray, test_size: float = 0.15) -> dict:
        """
        Fit the regressor with a row-level train/test split.

        NOTE: This split is at the data-point level, meaning trajectory points
        from the same (N, d_p) simulation can appear in both train and test sets.
        For a leakage-free evaluation, use train_config_split() instead.

        Parameters
        ----------
        X : shape (N_pts, 3)  — [x, N, d_p]
        y : shape (N_pts,)    — y_position

        Returns
        -------
        dict with train_r2, test_r2
        """
        X_tr, X_te, y_tr, y_te = train_test_split(
            X, y, test_size=test_size, random_state=42
        )

        self.model = RandomForestRegressor(
            n_estimators=100,
            max_depth=20,
            min_samples_split=10,
            min_samples_leaf=5,
            random_state=42,
            n_jobs=-1,
        )
        self.model.fit(X_tr, y_tr)
        self.y_range_global = float(y.max() - y.min()) or 1.0

        r2_tr = r2_score(y_tr, self.model.predict(X_tr))
        r2_te = r2_score(y_te, self.model.predict(X_te))
        return {"train_r2": r2_tr, "test_r2": r2_te}

    # ------------------------------------------------------------------
    def train_config_split(
        self,
        X: np.ndarray,
        y: np.ndarray,
        test_config_frac: float = 0.20,
        random_state: int = 42,
    ) -> Dict[str, Any]:
        """
        Fit the regressor with a configuration-level train/test split.

        Prevents data leakage by ensuring all trajectory points from a given
        (N, d_p) configuration appear exclusively in either the training set
        or the test set — never both.

        Parameters
        ----------
        X               : shape (N_pts, 3) — [x_position, N, d_p]
        y               : shape (N_pts,)   — y_position
        test_config_frac: fraction of unique (N, d_p) configs held out for test
        random_state    : seed for reproducibility

        Returns
        -------
        dict with keys:
          train_r2, test_r2, train_rmse, test_rmse,
          n_train_configs, n_test_configs,
          n_train_pts, n_test_pts,
          test_config_keys  (list of (N, d_p) tuples in test set)
        """
        # Extract unique (N, d_p) configuration keys from columns 1 and 2
        config_cols = X[:, 1:3]  # columns: [N, d_p]
        unique_configs = np.unique(config_cols, axis=0)  # shape (n_configs, 2)

        rng = np.random.default_rng(random_state)
        rng.shuffle(unique_configs)

        n_test_configs = max(1, int(len(unique_configs) * test_config_frac))
        test_config_set = set(map(tuple, unique_configs[:n_test_configs]))

        # Build boolean mask: True where the row belongs to a test configuration
        mask_test = np.array(
            [tuple(row) in test_config_set for row in config_cols],
            dtype=bool,
        )

        X_tr, y_tr = X[~mask_test], y[~mask_test]
        X_te, y_te = X[mask_test],  y[mask_test]

        if len(X_te) == 0:
            raise ValueError(
                "No test points after config-level split. "
                "Increase test_config_frac or check dataset size."
            )

        self.model = RandomForestRegressor(
            n_estimators=100,
            max_depth=20,
            min_samples_split=10,
            min_samples_leaf=5,
            random_state=random_state,
            n_jobs=-1,
        )
        self.model.fit(X_tr, y_tr)
        self.y_range_global = float(y.max() - y.min()) or 1.0

        y_pred_tr = self.model.predict(X_tr)
        y_pred_te = self.model.predict(X_te)

        r2_tr   = r2_score(y_tr, y_pred_tr)
        r2_te   = r2_score(y_te, y_pred_te)
        rmse_tr = float(np.sqrt(mean_squared_error(y_tr, y_pred_tr)))
        rmse_te = float(np.sqrt(mean_squared_error(y_te, y_pred_te)))

        test_keys = sorted(test_config_set, key=lambda t: (t[0], t[1]))

        return {
            "train_r2":         r2_tr,
            "test_r2":          r2_te,
            "train_rmse":       rmse_tr,
            "test_rmse":        rmse_te,
            "n_train_configs":  len(unique_configs) - n_test_configs,
            "n_test_configs":   n_test_configs,
            "n_train_pts":      int((~mask_test).sum()),
            "n_test_pts":       int(mask_test.sum()),
            "test_config_keys": test_keys,
        }

    # ------------------------------------------------------------------
    def predict_full_trajectory(
        self,
        N: int,
        d_p: float,
        n_points: int = 500,
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Predict the full y-trajectory for a single (N, d_p) combination.

        Parameters
        ----------
        N        : DLD period (number of rows per shift cycle)
        d_p      : particle diameter (μm)
        n_points : resolution of the trajectory

        Returns
        -------
        (x_arr, y_arr) both shape (n_points,)
        """
        if self.model is None:
            raise RuntimeError("Model not trained. Call train() or load().")
        if d_p > _PS_WARN_ABOVE:
            warnings.warn(
                f"Particle size {d_p} μm exceeds training range (max {_PS_WARN_ABOVE} μm). "
                "Trajectory prediction is extrapolated.",
                UserWarning,
                stacklevel=2,
            )

        x_arr = np.linspace(0.0, 90.0 * N, n_points)
        N_col = np.full(n_points, float(N))
        d_col = np.full(n_points, float(d_p))
        X = np.column_stack([x_arr, N_col, d_col])
        y_arr = self.model.predict(X)
        return x_arr, y_arr

    # ------------------------------------------------------------------
    def classify_trajectory_mode(self, y_arr: np.ndarray) -> str:
        """
        Heuristic mode detection from a y-trajectory array.

        Displacement ratio = (max(y) - min(y)) / y_range_global
        ratio > 0.5 → "bumped", else → "zigzag"
        """
        span = float(y_arr.max() - y_arr.min())
        ratio = span / self.y_range_global if self.y_range_global > 0 else 0.0
        return "bumped" if ratio > 0.5 else "zigzag"

    # ------------------------------------------------------------------
    def save(self, models_dir: Optional[str | Path] = None) -> Path:
        d = Path(models_dir) if models_dir else self.models_dir
        d.mkdir(parents=True, exist_ok=True)
        out = d / _SAVE_NAME
        joblib.dump({"model": self.model, "y_range_global": self.y_range_global}, out)
        return out

    def load(self, models_dir: Optional[str | Path] = None) -> "TrajectoryRegressor":
        d = Path(models_dir) if models_dir else self.models_dir
        bundle = joblib.load(d / _SAVE_NAME)
        self.model = bundle["model"]
        self.y_range_global = bundle["y_range_global"]
        return self
