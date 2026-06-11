"""Log-Periodic Power Law Singularity (LPPLS) crash model — native implementation.

Model (Filimonov & Sornette 2013 reparameterisation):
    ln p(t) = A + B*(tc - t)^m + C1*(tc - t)^m*cos(w*ln(tc-t))
                                + C2*(tc - t)^m*sin(w*ln(tc-t))
A bubble is faster-than-exponential growth with accelerating log-periodic
oscillations toward a critical time tc. For fixed nonlinear params (tc, m, w) the
linear params (A, B, C1, C2) are obtained by OLS (subordination), so we only
search the 3-D nonlinear space.

References: Sornette (2002); Filimonov & Sornette (2013, Physica A);
Demos & Sornette (2017). Complementary to the PSY/GSADF test.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.optimize import minimize


@dataclass
class LPPLSFit:
    tc: float          # critical time in index units (obs from window start)
    m: float
    omega: float
    A: float
    B: float
    C1: float
    C2: float
    sse: float
    n: int

    @property
    def tc_offset(self) -> float:
        """Obs from the LAST point to the predicted critical time (>0 => future)."""
        return self.tc - (self.n - 1)

    @property
    def is_bubble_shape(self) -> bool:
        """Sornette validity filters: 0<m<1, 2<=w<=25, B<0 (super-exponential up)."""
        return (0.0 < self.m < 1.0) and (2.0 <= self.omega <= 25.0) and (self.B < 0)


def _linear_fit(t, y, tc, m, w):
    dt = tc - t
    dt = np.where(dt <= 1e-8, 1e-8, dt)
    f = dt ** m
    ln = np.log(dt)
    g = f * np.cos(w * ln)
    h = f * np.sin(w * ln)
    X = np.column_stack([np.ones_like(t), f, g, h])
    coef, _, _, _ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ coef
    return coef, float(resid @ resid)


def _objective(params, t, y):
    tc, m, w = params
    if not (0.01 < m < 0.99 and 2.0 < w < 25.0 and tc > t[-1]):
        return 1e12
    try:
        _, sse = _linear_fit(t, y, tc, m, w)
    except Exception:
        return 1e12
    return sse


def fit_lppls(log_price: np.ndarray, n_starts: int = 12, seed: int = 7) -> LPPLSFit | None:
    """Fit LPPLS to a log-price window via multi-start local optimisation."""
    y = np.asarray(log_price, dtype=np.float64)
    y = y[np.isfinite(y)]
    n = y.shape[0]
    if n < 30:
        return None
    t = np.arange(n, dtype=np.float64)
    rng = np.random.default_rng(seed)
    best = None
    for _ in range(n_starts):
        tc0 = n - 1 + rng.uniform(1, 0.5 * n)
        m0 = rng.uniform(0.1, 0.9)
        w0 = rng.uniform(4, 15)
        res = minimize(
            _objective, x0=[tc0, m0, w0], args=(t, y),
            method="Nelder-Mead",
            options={"maxiter": 2000, "xatol": 1e-3, "fatol": 1e-6},
        )
        if best is None or res.fun < best.fun:
            best = res
    if best is None or best.fun >= 1e11:
        return None
    tc, m, w = best.x
    coef, sse = _linear_fit(t, y, tc, m, w)
    A, B, C1, C2 = coef
    return LPPLSFit(tc=float(tc), m=float(m), omega=float(w), A=float(A),
                    B=float(B), C1=float(C1), C2=float(C2), sse=float(sse), n=n)
