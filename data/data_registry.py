"""
DataRegistry — resolves paths to the three DLD CSV dataset directories.

Dataset summary
---------------
main : N=3–48, PS=1–14 μm (644 files), no gap info → gap_dist defaults to 45.0 μm
fine : N=3–45, PS=3.5–6.75 μm (602 files), no gap info → gap_dist defaults to 45.0 μm
gap  : N=9–30, G=25–40 μm  (471 files), full [N, G, d_p] metadata
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import yaml

# ---------------------------------------------------------------------------
# Hardcoded paths (also mirrored in config/default_config.yaml)
# ---------------------------------------------------------------------------
_DEFAULT_PATHS: Dict[str, str] = {
    "main": (
        r"C:\Users\tanbi\.vscode\Masters Research\Elizabeth Chen WSU REU Code"
        r"\DLD Data Labeled\Data (Row Shift & Particle Size), N 3-48, PS 1-14"
    ),
    "fine": (
        r"C:\Users\tanbi\.vscode\Masters Research\Elizabeth Chen WSU REU Code"
        r"\DLD Data Labeled\Data (Row Shift &  Particle size), N 3-45, PS 3.5-6.75"
    ),
    "gap": (
        r"C:\Users\tanbi\.vscode\Masters Research\Elizabeth Chen WSU REU Code"
        r"\DLD Data Labeled\Data (Row Shift with Gap Distance & Particle Size)"
    ),
}

# Regex patterns (same order as Dld_Simulation_File.py)
_PAT_GAP   = re.compile(r"N_(\d+)_g_([\d.]+)_particle_([\d.]+)_(bumped|zigzag|unknown)\.csv", re.IGNORECASE)
_PAT_LABEL = re.compile(r"N_(\d+)_particle_([\d.]+)_(bumped|zigzag|unknown)\.csv", re.IGNORECASE)
_PAT_PLAIN = re.compile(r"N_(\d+)_particle_([\d.]+)\.csv", re.IGNORECASE)


def get_metadata_from_filename(path: Path) -> Optional[Dict]:
    """
    Parse filename → {N, gap_dist, particle_size, path_type, source_pattern}.

    Returns None if the filename does not match any known pattern.
    gap_dist defaults to 45.0 μm when not encoded in the filename.
    """
    name = path.name

    m = _PAT_GAP.match(name)
    if m:
        return dict(
            N=int(m.group(1)),
            gap_dist=float(m.group(2)),
            particle_size=float(m.group(3)),
            path_type=m.group(4).lower(),
            source_pattern="gap",
        )

    m = _PAT_LABEL.match(name)
    if m:
        return dict(
            N=int(m.group(1)),
            gap_dist=45.0,
            particle_size=float(m.group(2)),
            path_type=m.group(3).lower(),
            source_pattern="label",
        )

    m = _PAT_PLAIN.match(name)
    if m:
        return dict(
            N=int(m.group(1)),
            gap_dist=45.0,
            particle_size=float(m.group(2)),
            path_type="unknown",
            source_pattern="plain",
        )

    return None


class DataRegistry:
    """
    Central registry for the three DLD labeled dataset directories.

    Parameters
    ----------
    config_path : str | Path | None
        Optional path to a YAML config file.  If None, hardcoded defaults are
        used.  The config may override the path under keys
        ``paths.data_main``, ``paths.data_fine``, ``paths.data_gap``.
    """

    def __init__(self, config_path: Optional[str | Path] = None):
        paths = dict(_DEFAULT_PATHS)

        if config_path is not None:
            with open(config_path) as f:
                cfg = yaml.safe_load(f)
            p = cfg.get("paths", {})
            if "data_main" in p:
                paths["main"] = p["data_main"]
            if "data_fine" in p:
                paths["fine"] = p["data_fine"]
            if "data_gap" in p:
                paths["gap"] = p["data_gap"]

        self._dirs: Dict[str, Path] = {k: Path(v) for k, v in paths.items()}

    # ------------------------------------------------------------------
    def get_dir(self, dataset: str) -> Path:
        if dataset not in self._dirs:
            raise ValueError(f"Unknown dataset '{dataset}'. Choose from: {list(self._dirs)}")
        d = self._dirs[dataset]
        if not d.exists():
            raise FileNotFoundError(f"Dataset directory not found: {d}")
        return d

    def list_files(
        self,
        dataset: str = "all",
        label_filter: Optional[str] = None,
    ) -> List[Path]:
        """
        Return sorted list of CSV paths.

        Parameters
        ----------
        dataset      : "main", "fine", "gap", or "all"
        label_filter : None (all) | "bumped" | "zigzag" | "unknown"
        """
        datasets = list(self._dirs) if dataset == "all" else [dataset]
        result: List[Path] = []

        for ds in datasets:
            d = self.get_dir(ds)
            for p in sorted(d.glob("*.csv")):
                meta = get_metadata_from_filename(p)
                if meta is None:
                    continue
                if label_filter is not None and meta["path_type"] != label_filter.lower():
                    continue
                result.append(p)

        return result

    def summary(self) -> Dict[str, Dict]:
        """Return counts by dataset and label."""
        out: Dict[str, Dict] = {}
        for ds in self._dirs:
            counts: Dict[str, int] = {"bumped": 0, "zigzag": 0, "unknown": 0, "unreadable": 0}
            try:
                for p in self._dirs[ds].glob("*.csv"):
                    meta = get_metadata_from_filename(p)
                    if meta is None:
                        counts["unreadable"] += 1
                    else:
                        counts[meta["path_type"]] = counts.get(meta["path_type"], 0) + 1
            except FileNotFoundError:
                counts = {"error": "directory not found"}
            out[ds] = counts
        return out
