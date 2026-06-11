"""Calendar / seasonal effects, including Qatar-specific ones.

The Ramadan effect (higher, calmer returns during Ramadan) is a documented anomaly
in Muslim-majority equity markets and is plausibly under-arbitraged in the QSE.
Turn-of-month and day-of-week effects are classic recurring seasonalities.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

# Approximate Gregorian Ramadan ranges (start, end inclusive), 2010-2026.
RAMADAN = {
    2010: ("2010-08-11", "2010-09-09"), 2011: ("2011-08-01", "2011-08-29"),
    2012: ("2012-07-20", "2012-08-18"), 2013: ("2013-07-09", "2013-08-07"),
    2014: ("2014-06-28", "2014-07-27"), 2015: ("2015-06-18", "2015-07-16"),
    2016: ("2016-06-06", "2016-07-05"), 2017: ("2017-05-27", "2017-06-24"),
    2018: ("2018-05-16", "2018-06-14"), 2019: ("2019-05-06", "2019-06-04"),
    2020: ("2020-04-24", "2020-05-23"), 2021: ("2021-04-13", "2021-05-12"),
    2022: ("2022-04-02", "2022-05-01"), 2023: ("2023-03-23", "2023-04-20"),
    2024: ("2024-03-11", "2024-04-09"), 2025: ("2025-03-01", "2025-03-29"),
    2026: ("2026-02-18", "2026-03-19"),
}


def ramadan_mask(index: pd.DatetimeIndex) -> pd.Series:
    mask = pd.Series(False, index=index)
    for _, (a, b) in RAMADAN.items():
        mask |= (index >= pd.Timestamp(a)) & (index <= pd.Timestamp(b))
    return mask


def turn_of_month_mask(index: pd.DatetimeIndex, window: int = 3) -> pd.Series:
    """Last `window` and first `window` trading days of each month."""
    df = pd.DataFrame(index=index)
    df["ym"] = index.to_period("M")
    pos = df.groupby("ym").cumcount()
    size = df.groupby("ym")["ym"].transform("size").values
    from_end = size - 1 - pos
    return pd.Series((pos < window) | (from_end < window), index=index)


def seasonal_report(market_ret: pd.Series) -> pd.DataFrame:
    """Mean daily return inside vs outside each calendar effect, with t-stats."""
    r = market_ret.dropna()
    idx = r.index
    rows = []
    masks = {
        "Ramadan": ramadan_mask(idx),
        "Turn-of-month": turn_of_month_mask(idx),
        "Monday": pd.Series(idx.dayofweek == 0, index=idx),  # QSE week is Sun-Thu
        "Sunday": pd.Series(idx.dayofweek == 6, index=idx),
        "Thursday": pd.Series(idx.dayofweek == 3, index=idx),
    }
    for name, m in masks.items():
        m = m.reindex(idx).fillna(False)
        inside, outside = r[m.values], r[~m.values]
        if len(inside) < 10:
            continue
        diff = inside.mean() - outside.mean()
        # two-sample t (unequal var)
        s1, s2 = inside.var(ddof=1), outside.var(ddof=1)
        n1, n2 = len(inside), len(outside)
        se = np.sqrt(s1 / n1 + s2 / n2)
        tval = diff / se if se > 0 else np.nan
        rows.append({
            "effect": name, "n_in": n1,
            "mean_in_bps": round(inside.mean() * 1e4, 2),
            "mean_out_bps": round(outside.mean() * 1e4, 2),
            "diff_bps": round(diff * 1e4, 2),
            "ann_diff_pct": round(diff * 252 * 100, 1),
            "t_stat": round(tval, 2),
        })
    return pd.DataFrame(rows).sort_values("t_stat", key=lambda s: s.abs(), ascending=False)
