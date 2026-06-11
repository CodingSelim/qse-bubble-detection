"""Performance statistics for a strategy return stream."""
from __future__ import annotations

import numpy as np
import pandas as pd


def performance_stats(ret: pd.Series, periods_per_year: int = 252, rf: float = 0.0) -> dict:
    """Summary stats for a periodic (e.g. daily/weekly) return series."""
    r = pd.Series(ret).dropna()
    n = len(r)
    if n < 5:
        return {"n": n, "cagr": np.nan, "vol": np.nan, "sharpe": np.nan,
                "maxdd": np.nan, "hit": np.nan, "total_return": np.nan}
    excess = r - rf / periods_per_year
    mean = r.mean()
    vol = r.std(ddof=1)
    ann_ret = (1 + r).prod() ** (periods_per_year / n) - 1
    ann_vol = vol * np.sqrt(periods_per_year)
    sharpe = (excess.mean() / vol * np.sqrt(periods_per_year)) if vol > 0 else np.nan
    curve = (1 + r).cumprod()
    dd = curve / curve.cummax() - 1
    return {
        "n": n,
        "total_return": float((1 + r).prod() - 1),
        "cagr": float(ann_ret),
        "vol": float(ann_vol),
        "sharpe": float(sharpe),
        "maxdd": float(dd.min()),
        "hit": float((r > 0).mean()),
        "mean_period": float(mean),
    }


def t_stat(ret: pd.Series) -> float:
    """t-stat of mean return != 0 (Newey-West-naive; for screening only)."""
    r = pd.Series(ret).dropna()
    if len(r) < 5 or r.std(ddof=1) == 0:
        return np.nan
    return float(r.mean() / (r.std(ddof=1) / np.sqrt(len(r))))
