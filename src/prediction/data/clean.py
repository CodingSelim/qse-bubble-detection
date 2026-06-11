"""Bad-tick cleaning for QSE price series.

The Qatar Exchange enforces a ~10% daily price limit, so any single-day move far
beyond that which immediately reverses is a data artifact (bad print), not a real
trade. We replace such isolated spikes with the geometric mean of their neighbours
so they don't manufacture spurious explosive signals.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def clean_spikes(price: pd.Series, log_thresh: float = 0.20, revert_frac: float = 0.5) -> pd.Series:
    """Remove isolated spike-and-revert artifacts from a price series.

    A point t is a bad tick if |r_t| > log_thresh and r_{t+1} reverses at least
    `revert_frac` of it (opposite sign, comparable magnitude).
    """
    s = price.copy().astype(float)
    vals = s.to_numpy(dtype=float, copy=True)
    logp = np.log(vals)
    r = np.diff(logp)
    n = len(vals)
    fixed = 0
    for t in range(1, n - 1):
        rt = r[t - 1]
        rt1 = r[t]
        if abs(rt) > log_thresh and (np.sign(rt) != np.sign(rt1)) and abs(rt1) > revert_frac * abs(rt):
            # geometric interpolation between neighbours
            vals[t] = np.sqrt(vals[t - 1] * vals[t + 1])
            logp = np.log(vals)
            r = np.diff(logp)
            fixed += 1
    out = pd.Series(vals, index=s.index, name=s.name)
    out.attrs["spikes_fixed"] = fixed
    return out


def clean_panel(panel: pd.DataFrame, **kw) -> pd.DataFrame:
    cleaned = {}
    total = 0
    for col in panel.columns:
        c = clean_spikes(panel[col].dropna(), **kw)
        total += c.attrs.get("spikes_fixed", 0)
        cleaned[col] = c
    out = pd.DataFrame(cleaned).reindex(panel.index)
    out.attrs["spikes_fixed"] = total
    return out
