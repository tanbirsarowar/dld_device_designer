"""
DLDDataLoader — loads all three datasets into DLDRecord lists.

Ported from Dld_Simulation_File.py (Elizabeth Chen, 2024) with extensions:
  - dataclass wrapper
  - builds trajectory regression dataset  [x, N, d_p] → y
  - builds mode classification dataset    [N, G, d_p] → {0=zigzag, 1=bumped}

Convention (from DLD_trajectory_and_critical_diameter_analysis_FIXED3.ipynb):
  x_end = 90 * N  (units: μm in COMSOL output)
  Inlet artefacts: rows with x < 0 are dropped.
"""

from __future__ import annotations

import warnings
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional, Tuple

import numpy as np
import pandas as pd

from data.data_registry import DataRegistry, get_metadata_from_filename


# ---------------------------------------------------------------------------
# DLDRecord dataclass
# ---------------------------------------------------------------------------
@dataclass
class DLDRecord:
    N: int
    particle_size: float           # μm
    gap_dist: float                # μm  (NaN → 45.0 default)
    path_type: str                 # "bumped" | "zigzag"
    data: pd.DataFrame             # columns: x, y (and possibly others)
    source_dataset: str            # "main" | "fine" | "gap"
    filepath: Path = field(repr=False)


# ---------------------------------------------------------------------------
# Loader
# ---------------------------------------------------------------------------
class DLDDataLoader:
    """
    Loads DLD CSV trajectories from the three dataset directories.

    Parameters
    ----------
    registry : DataRegistry
    """

    def __init__(self, registry: Optional[DataRegistry] = None):
        self.registry = registry or DataRegistry()

    # ------------------------------------------------------------------
    def _load_csv(self, path: Path) -> Optional[pd.DataFrame]:
        """Load a single trajectory CSV.  Returns None on error."""
        try:
            df = pd.read_csv(path, skiprows=7)
            # Rename the leading '%' column that COMSOL adds
            if "% x" in df.columns:
                df = df.rename(columns={"% x": "x"})
            # Drop last row (spurious t=0.400 appended by COMSOL)
            df = df.iloc[:-1]
            # Drop inlet artefacts
            df = df[df["x"] >= 0].reset_index(drop=True)
            return df
        except Exception as e:
            warnings.warn(f"Could not load {path.name}: {e}")
            return None

    def load_records(
        self,
        datasets: List[str] | str = "all",
        exclude_unknown: bool = True,
    ) -> List[DLDRecord]:
        """
        Load all labeled trajectory records.

        Parameters
        ----------
        datasets        : "all" | ["main", "fine", "gap"]
        exclude_unknown : drop files with path_type == "unknown"
        """
        if isinstance(datasets, str):
            datasets = list(self.registry._dirs) if datasets == "all" else [datasets]

        records: List[DLDRecord] = []
        for ds in datasets:
            for path in self.registry.list_files(dataset=ds):
                meta = get_metadata_from_filename(path)
                if meta is None:
                    continue
                if exclude_unknown and meta["path_type"] == "unknown":
                    continue
                df = self._load_csv(path)
                if df is None or len(df) < 5:
                    continue
                records.append(
                    DLDRecord(
                        N=meta["N"],
                        particle_size=meta["particle_size"],
                        gap_dist=meta["gap_dist"],
                        path_type=meta["path_type"],
                        data=df,
                        source_dataset=ds,
                        filepath=path,
                    )
                )
        return records

    # ------------------------------------------------------------------
    def build_trajectory_dataset(
        self,
        records: Optional[List[DLDRecord]] = None,
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Build (X, y) for the trajectory regressor.

        X : [x_position, N, particle_size]
        y : y_position

        All rows from all trajectories are concatenated.
        """
        if records is None:
            records = self.load_records()

        X_list, y_list = [], []
        for rec in records:
            df = rec.data
            if "x" not in df.columns or "y" not in df.columns:
                continue
            n_pts = len(df)
            N_col = np.full(n_pts, rec.N, dtype=float)
            d_col = np.full(n_pts, rec.particle_size, dtype=float)
            X_list.append(np.column_stack([df["x"].values, N_col, d_col]))
            y_list.append(df["y"].values)

        X = np.vstack(X_list)
        y = np.concatenate(y_list)
        return X, y

    # ------------------------------------------------------------------
    def build_classification_dataset(
        self,
        records: Optional[List[DLDRecord]] = None,
        gap_only: bool = True,
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Build (X, y) for the mode classifier.

        X : [N, gap_dist, particle_size]
        y : 0=zigzag, 1=bumped

        Parameters
        ----------
        gap_only : use only the gap dataset (full [N, G, d_p] metadata)
        """
        if records is None:
            records = self.load_records(
                datasets=["gap"] if gap_only else "all"
            )

        X_list, y_list = [], []
        for rec in records:
            if rec.path_type not in ("zigzag", "bumped"):
                continue
            X_list.append([rec.N, rec.gap_dist, rec.particle_size])
            y_list.append(1 if rec.path_type == "bumped" else 0)

        X = np.array(X_list, dtype=float)
        y = np.array(y_list, dtype=int)

        n_zig = (y == 0).sum()
        n_bmp = (y == 1).sum()
        if n_zig < 50:
            warnings.warn(
                f"ModeClassifier class imbalance: {n_zig} zigzag vs {n_bmp} bumped. "
                "Zigzag recall will be poor.",
                UserWarning,
                stacklevel=2,
            )

        return X, y

    # ------------------------------------------------------------------
    def build_augmented_classification_dataset(
        self,
        records: Optional[List[DLDRecord]] = None,
        gap_only: bool = True,
        n_factors: int = 8,
        dp_min: float = 1.0,
        dp_max: float = 17.0,
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Build (X, y) for the mode classifier, augmented with synthetic
        near-transition examples derived from the Davis 2006 D_c formula.

        The gap dataset contains only ~16 zigzag vs ~455 bumped records because
        the tested particle sizes happen to lie above D_c for most (N, G)
        conditions.  The MLP trained on raw data learns a spurious boundary at
        dp ≈ 2–3 µm rather than the true D_c(N, G).

        Synthetic examples are drawn symmetrically around D_c_Davis for every
        (N, G) pair in the optimisation design space.  Labels: dp < D_c → zigzag,
        dp > D_c → bumped.

        Parameters
        ----------
        records    : pre-loaded DLDRecord list (loads gap dataset if None)
        gap_only   : passed to load_records if records is None
        n_factors  : synthetic dp values on each side of D_c per (N, G) pair
        dp_min     : lower bound of valid particle size range (µm)
        dp_max     : upper bound of valid particle size range (µm)
        """
        # --- real COMSOL data ---
        X_real, y_real = self.build_classification_dataset(
            records=records, gap_only=gap_only
        )

        # --- synthetic near-transition examples ---
        N_vals = list(range(9, 31))
        G_vals = [25.0, 27.5, 30.0, 32.5, 35.0, 37.5, 40.0]

        low_factors  = np.linspace(0.35, 0.92, n_factors)   # dp < D_c → zigzag
        high_factors = np.linspace(1.08, 1.65, n_factors)   # dp > D_c → bumped
        # Synthetic bumped examples use a relaxed upper bound (25 µm) so that
        # high-D_c conditions (e.g. N=9, G=30 where D_c≈14.6 µm) still get
        # enough bumped training examples even when 1.08*D_c > dp_max.
        dp_max_syn_bumped = max(dp_max, 25.0)

        X_syn, y_syn = [], []
        dc_prefactor, dc_exponent = 1.4, 0.48
        for N in N_vals:
            for G in G_vals:
                dc = dc_prefactor * (1.0 / N) ** dc_exponent * G
                for f in low_factors:
                    dp = dc * f
                    if dp_min <= dp <= dp_max:
                        X_syn.append([float(N), float(G), dp])
                        y_syn.append(0)   # zigzag
                for f in high_factors:
                    dp = dc * f
                    if dp_min <= dp <= dp_max_syn_bumped:
                        X_syn.append([float(N), float(G), dp])
                        y_syn.append(1)   # bumped

        X_syn = np.array(X_syn, dtype=float)
        y_syn = np.array(y_syn, dtype=int)

        X = np.vstack([X_real, X_syn])
        y = np.concatenate([y_real, y_syn])

        n_zig = (y == 0).sum()
        n_bmp = (y == 1).sum()
        print(
            f"[DataLoader] Augmented dataset: {len(X_real)} real + {len(X_syn)} synthetic "
            f"= {len(X)} total ({n_zig} zigzag, {n_bmp} bumped)"
        )
        return X, y
