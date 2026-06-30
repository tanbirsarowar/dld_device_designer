"""
CriticalDiameterEstimator — finds D_c by bisection using the mode classifier,
and provides the Davis 2006 theoretical estimate.

D_c is defined as the particle size at which the transport mode transitions
from zigzag to bumped (i.e., mode(d_p - ε) = zigzag, mode(d_p + ε) = bumped).

Theory (Davis 2006):
    D_c = 1.4 * (1/N)^0.48 * G
"""

from __future__ import annotations

import math
import warnings
from dataclasses import dataclass
from typing import Optional

from models.mode_classifier import ModeClassifier
from models.trajectory_regressor import TrajectoryRegressor

_DC_PREFACTOR = 1.4
_DC_EXPONENT  = 0.48
_PS_WARN_ABOVE = 14.0


@dataclass
class DCResult:
    N: int
    G: float                      # μm
    D_c: float                    # μm (ML bisection estimate)
    D_c_theory: float             # μm (Davis 2006)
    confidence: str               # "high" | "medium" | "low"
    transition_sharpness: float   # width of transition region (μm)
    extrapolated: bool            # True if D_c > 14 μm


class CriticalDiameterEstimator:
    """
    Estimates D_c for a given (N, G) pair.

    Parameters
    ----------
    classifier        : trained ModeClassifier
    regressor         : trained TrajectoryRegressor (for alternative heuristic)
    dp_min, dp_max    : search range (μm)
    tol               : bisection convergence tolerance (μm)
    max_iter          : max bisection iterations
    """

    def __init__(
        self,
        classifier: ModeClassifier,
        regressor: Optional[TrajectoryRegressor] = None,
        dp_min: float = 1.0,
        dp_max: float = 17.0,
        tol: float = 0.1,
        max_iter: int = 30,
    ):
        self.classifier = classifier
        self.regressor = regressor
        self.dp_min = dp_min
        self.dp_max = dp_max
        self.tol = tol
        self.max_iter = max_iter

    # ------------------------------------------------------------------
    @staticmethod
    def theoretical_dc(N: int, G: float) -> float:
        """
        Davis 2006 formula: D_c = 1.4 * (1/N)^0.48 * G

        Parameters
        ----------
        N : period number
        G : gap distance (μm)

        Returns
        -------
        D_c in μm
        """
        return _DC_PREFACTOR * (1.0 / N) ** _DC_EXPONENT * G

    # ------------------------------------------------------------------
    def _is_bumped(self, N: int, G: float, d_p: float, threshold: float = 0.75) -> bool:
        """
        Return True if classifier predicts 'bumped' with probability >= threshold.

        Using threshold > 0.5 filters weak false-positive bumped predictions that
        arise at very small d_p from high-N/small-G training examples leaking into
        low-N/large-G feature space.
        """
        proba = self.classifier.predict_proba(N, G, d_p)
        return proba["bumped"] >= threshold

    # ------------------------------------------------------------------
    def estimate_by_bisection(self, N: int, G: float) -> DCResult:
        """
        Binary search for D_c using the mode classifier.

        The search assumes the mode function is monotone: zigzag for small d_p,
        bumped for large d_p.  If the boundary is not found within the search
        range, D_c is reported as the corresponding bound.

        The lower bound is raised to max(dp_min, 0.30 * D_c_theory) to skip the
        small-dp region where training-data leakage causes spurious 'bumped'
        predictions.

        Returns
        -------
        DCResult
        """
        d_c_theory = self.theoretical_dc(N, G)
        # Start bisection above the contaminated very-small-dp region
        lo = max(self.dp_min, 0.30 * d_c_theory)
        hi = self.dp_max

        # Edge cases: if entire range is one mode
        if self._is_bumped(N, G, lo):
            dc = lo
            sharpness = 0.0
            confidence = "low"
        elif not self._is_bumped(N, G, hi):
            dc = hi
            sharpness = 0.0
            confidence = "low"
        else:
            for _ in range(self.max_iter):
                mid = 0.5 * (lo + hi)
                if self._is_bumped(N, G, mid):
                    hi = mid
                else:
                    lo = mid
                if (hi - lo) < self.tol:
                    break
            dc = 0.5 * (lo + hi)
            sharpness = hi - lo
            confidence = "high" if sharpness < 2 * self.tol else "medium"

        extrapolated = dc > _PS_WARN_ABOVE
        if extrapolated:
            warnings.warn(
                f"Estimated D_c={dc:.2f} μm > training max {_PS_WARN_ABOVE} μm. "
                "Result is extrapolated.",
                UserWarning,
                stacklevel=2,
            )

        return DCResult(
            N=N,
            G=G,
            D_c=round(dc, 3),
            D_c_theory=round(self.theoretical_dc(N, G), 3),
            confidence=confidence,
            transition_sharpness=round(sharpness, 3),
            extrapolated=extrapolated,
        )

    # ------------------------------------------------------------------
    def scan_dc_vs_N(
        self,
        G: float,
        N_values: Optional[list] = None,
    ) -> list:
        """Scan D_c over a range of N values for fixed G."""
        if N_values is None:
            N_values = list(range(9, 31))
        return [self.estimate_by_bisection(N, G) for N in N_values]
