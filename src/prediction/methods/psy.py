"""Phillips-Shi-Yu (PSY) explosive-root bubble tests: SADF, GSADF, BSADF.

Native implementation validated against simulated explosive / random-walk series.
Uses a prefix-sum closed form for the lag-0 right-tailed ADF statistic so the
double-recursive GSADF runs in O(T^2) instead of O(T^3), accelerated with numba.

References
----------
Phillips, Shi & Yu (2015), Int. Economic Review 56(4): GSADF / BSADF.
Phillips, Wu & Yu (2011): SADF.
Critical values via wild bootstrap (Rademacher) for heteroskedasticity robustness
(psymonitor composite-bootstrap rationale).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numba import njit, prange


def default_min_window(n: int) -> int:
    """PSY rule of thumb: r0 = 0.01 + 1.8/sqrt(T); returns window size in obs."""
    r0 = 0.01 + 1.8 / np.sqrt(n)
    return max(3, int(np.floor(r0 * n)))


@njit(cache=True, fastmath=True)
def _bsadf_sequence(y, minw):
    """Backward sup-ADF sequence (lag 0, with intercept) via prefix sums.

    Returns an array `bsadf` of length T where bsadf[j] = sup over start i of the
    right-tailed ADF t-stat on the window y[i..j]; entries before the first valid
    endpoint are NaN. Also returns the GSADF scalar = max of the sequence.
    """
    T = y.shape[0]
    m = T - 1  # number of (x=y[k], d=y[k+1]-y[k]) regression pairs, k=0..m-1

    # Prefix sums over k of: x, d, x*x, x*d, d*d  (length m+1, P[0]=0)
    Px = np.zeros(m + 1)
    Pd = np.zeros(m + 1)
    Pxx = np.zeros(m + 1)
    Pxd = np.zeros(m + 1)
    Pdd = np.zeros(m + 1)
    for k in range(m):
        x = y[k]
        d = y[k + 1] - y[k]
        Px[k + 1] = Px[k] + x
        Pd[k + 1] = Pd[k] + d
        Pxx[k + 1] = Pxx[k] + x * x
        Pxd[k + 1] = Pxd[k] + x * d
        Pdd[k + 1] = Pdd[k] + d * d

    bsadf = np.full(T, np.nan)
    # endpoint j corresponds to regression pairs k = i .. j-1  (n = j - i pairs)
    for j in range(minw, T):
        best = -np.inf
        # window start i so that n = j - i >= minw
        for i in range(0, j - minw + 1):
            n = j - i  # number of pairs
            Sx = Px[j] - Px[i]
            Sd = Pd[j] - Pd[i]
            Sxx = Pxx[j] - Pxx[i]
            Sxd = Pxd[j] - Pxd[i]
            Sdd = Pdd[j] - Pdd[i]
            nf = float(n)
            Sxx_c = Sxx - Sx * Sx / nf
            if Sxx_c <= 1e-12:
                continue
            Sxd_c = Sxd - Sx * Sd / nf
            Sdd_c = Sdd - Sd * Sd / nf
            beta = Sxd_c / Sxx_c
            ssr = Sdd_c - beta * Sxd_c
            dof = nf - 2.0
            if dof <= 0.0 or ssr < 0.0:
                continue
            sigma2 = ssr / dof
            if sigma2 <= 1e-300:
                continue
            se = np.sqrt(sigma2 / Sxx_c)
            if se <= 1e-300:
                continue
            tstat = beta / se
            if tstat > best:
                best = tstat
        bsadf[j] = best
    return bsadf


@njit(cache=True, fastmath=True)
def _sadf_value(y, minw):
    """SADF = sup over endpoints j of ADF on the *fixed-start* window y[0..j]."""
    T = y.shape[0]
    Px = 0.0
    Pd = 0.0
    Pxx = 0.0
    Pxd = 0.0
    Pdd = 0.0
    best = -np.inf
    for k in range(T - 1):
        x = y[k]
        d = y[k + 1] - y[k]
        Px += x
        Pd += d
        Pxx += x * x
        Pxd += x * d
        Pdd += d * d
        n = k + 1
        if n < minw:
            continue
        nf = float(n)
        Sxx_c = Pxx - Px * Px / nf
        if Sxx_c <= 1e-12:
            continue
        Sxd_c = Pxd - Px * Pd / nf
        Sdd_c = Pdd - Pd * Pd / nf
        beta = Sxd_c / Sxx_c
        ssr = Sdd_c - beta * Sxd_c
        dof = nf - 2.0
        if dof <= 0.0 or ssr < 0.0:
            continue
        se = np.sqrt((ssr / dof) / Sxx_c)
        if se <= 1e-300:
            continue
        t = beta / se
        if t > best:
            best = t
    return best


@njit(cache=True, parallel=True, fastmath=True)
def _mc_bsadf(T, minw, n_sim, seed):
    """Canonical null distribution: iid standard-normal random walks (PSY/exuber).

    The null for the right-tailed unit-root test is a driftless Gaussian random
    walk. Critical values are data-independent (depend only on T and minw), which
    is what reproduces the published PSY/exuber critical-value tables.
    Returns BSADF sequences, shape (n_sim, T).
    """
    np.random.seed(seed)
    out = np.empty((n_sim, T))
    for b in prange(n_sim):
        ypath = np.empty(T)
        ypath[0] = 0.0
        for t in range(T - 1):
            ypath[t + 1] = ypath[t] + np.random.normal(0.0, 1.0)
        out[b] = _bsadf_sequence(ypath, minw)
    return out


@njit(cache=True, parallel=True, fastmath=True)
def _wild_bootstrap_bsadf(diffs, minw, n_boot, seed):
    """Wild bootstrap on the data's own first differences (Rademacher signs).

    Heteroskedasticity-robust alternative to the Gaussian MC. Kept as a robustness
    check; sensitive to extreme single-day jumps, so not the default engine.
    Returns BSADF sequences, shape (n_boot, T) where T = len(diffs)+1.
    """
    np.random.seed(seed)
    m = diffs.shape[0]
    T = m + 1
    out = np.empty((n_boot, T))
    mean_d = 0.0
    for i in range(m):
        mean_d += diffs[i]
    mean_d /= m
    dd = np.empty(m)
    for i in range(m):
        dd[i] = diffs[i] - mean_d
    for b in prange(n_boot):
        ypath = np.empty(T)
        ypath[0] = 0.0
        for t in range(m):
            w = 1.0 if np.random.random() < 0.5 else -1.0
            ypath[t + 1] = ypath[t] + w * dd[t]
        out[b] = _bsadf_sequence(ypath, minw)
    return out


@dataclass
class PSYResult:
    """Outcome of a PSY/GSADF test on one series."""

    gsadf: float
    sadf: float
    gsadf_cv: dict          # {0.90,0.95,0.99: critical value}
    bsadf: np.ndarray       # length-T BSADF sequence (NaN before first endpoint)
    bsadf_cv: np.ndarray    # length-T 95% time-varying critical sequence (NaN where N/A)
    is_bubble: np.ndarray   # bool length-T: BSADF > 95% CV (after min-duration rule)
    min_window: int
    n: int

    @property
    def gsadf_significant(self) -> bool:
        return self.gsadf > self.gsadf_cv[0.95]


def run_psy(
    series: np.ndarray,
    min_window: int | None = None,
    n_boot: int = 499,
    seed: int = 12345,
    alphas: tuple[float, ...] = (0.90, 0.95, 0.99),
    cv_method: str = "mc",
) -> PSYResult:
    """Full PSY analysis of a (log) price series.

    Parameters
    ----------
    series : 1-D array of the level (use log price for financial series).
    min_window : minimum recursion window; default PSY rule of thumb.
    n_boot : Monte-Carlo / bootstrap replications for critical values.
    cv_method : 'mc' (iid Gaussian random-walk Monte Carlo, canonical PSY/exuber
        default) or 'wild' (wild bootstrap on the data's own returns, robustness).
    """
    y = np.asarray(series, dtype=np.float64)
    y = y[np.isfinite(y)]
    n = y.shape[0]
    if n < 20:
        raise ValueError(f"series too short for PSY: n={n}")
    minw = min_window or default_min_window(n)

    bsadf = _bsadf_sequence(y, minw)
    gsadf = float(np.nanmax(bsadf))
    sadf = float(_sadf_value(y, minw))

    if cv_method == "wild":
        boot = _wild_bootstrap_bsadf(np.diff(y), minw, n_boot, seed)
    else:
        boot = _mc_bsadf(n, minw, n_boot, seed)
    boot_gsadf = np.nanmax(boot, axis=1)
    gsadf_cv = {a: float(np.nanquantile(boot_gsadf, a)) for a in alphas}

    # Time-varying 95% critical sequence for date-stamping (pointwise bootstrap quantile)
    with np.errstate(invalid="ignore"):
        bsadf_cv = np.nanquantile(boot, 0.95, axis=0)

    min_dur = max(1, int(np.floor(np.log(n))))
    is_bubble = _datestamp(bsadf, bsadf_cv, min_dur)

    return PSYResult(
        gsadf=gsadf, sadf=sadf, gsadf_cv=gsadf_cv, bsadf=bsadf,
        bsadf_cv=bsadf_cv, is_bubble=is_bubble, min_window=minw, n=n,
    )


def _datestamp(bsadf: np.ndarray, cv: np.ndarray, min_duration: int) -> np.ndarray:
    """Flag bubble periods: BSADF above CV for at least `min_duration` consecutive obs."""
    above = np.zeros_like(bsadf, dtype=bool)
    valid = np.isfinite(bsadf) & np.isfinite(cv)
    above[valid] = bsadf[valid] > cv[valid]
    out = np.zeros_like(above)
    T = above.shape[0]
    i = 0
    while i < T:
        if above[i]:
            j = i
            while j < T and above[j]:
                j += 1
            if (j - i) >= min_duration:
                out[i:j] = True
            i = j
        else:
            i += 1
    return out
