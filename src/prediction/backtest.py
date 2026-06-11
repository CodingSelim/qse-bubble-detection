"""Backtest harness: cross-sectional ranked portfolios and market-timing overlays.

Discipline baked in:
- decisions use only information available at the rebalance date (no look-ahead);
- returns are applied to the NEXT period (signal at t -> held over t..t+1);
- transaction costs charged on turnover at each rebalance;
- a configurable holdout split separates discovery from validation.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from prediction.metrics import performance_stats, t_stat


def daily_returns(panel: pd.DataFrame) -> pd.DataFrame:
    return panel.sort_index().pct_change()


def _rebal_index(index: pd.DatetimeIndex, freq: str) -> pd.DatetimeIndex:
    """Last trading day on or before each period end for the given freq (W/M)."""
    s = pd.Series(index, index=index)
    return s.resample(freq).last().dropna().values


def cross_sectional_backtest(
    signal: pd.DataFrame,
    panel: pd.DataFrame,
    freq: str = "W-FRI",
    quantile: float = 0.2,
    long_short: bool = True,
    cost_bps: float = 15.0,
    min_names: int = 8,
) -> dict:
    """Rank stocks by `signal` each rebalance; long top quantile, optionally short
    bottom; equal weight; hold one period; net of costs.

    `signal` and `panel` are daily [date x ticker]; higher signal = expected higher
    forward return (flip the sign upstream for reversal-type signals).
    """
    panel = panel.sort_index()
    rebal_prices = panel.resample(freq).last()
    rebal_sig = signal.resample(freq).last()
    fwd = rebal_prices.pct_change().shift(-1)  # return over the holding period after t

    common = rebal_sig.index.intersection(fwd.index)
    rebal_sig = rebal_sig.loc[common]
    fwd = fwd.loc[common]

    rets, prev_long, prev_short = [], set(), set()
    dates = []
    for t in rebal_sig.index:
        s = rebal_sig.loc[t].dropna()
        f = fwd.loc[t]
        s = s[s.index.isin(f.dropna().index)]
        if len(s) < min_names:
            continue
        k = max(1, int(np.floor(len(s) * quantile)))
        ranked = s.sort_values()
        longs = list(ranked.index[-k:])
        shorts = list(ranked.index[:k])
        r_long = f[longs].mean()
        r_short = f[shorts].mean() if long_short else 0.0
        gross = r_long - r_short if long_short else r_long
        # turnover cost: fraction of names changed since last rebalance
        turn = len(set(longs) ^ prev_long) / max(len(longs) + len(prev_long), 1)
        if long_short:
            turn += len(set(shorts) ^ prev_short) / max(len(shorts) + len(prev_short), 1)
        cost = turn * cost_bps / 1e4
        rets.append(gross - cost)
        dates.append(t)
        prev_long, prev_short = set(longs), set(shorts)

    series = pd.Series(rets, index=pd.DatetimeIndex(dates), name="strategy")
    ppy = 52 if freq.startswith("W") else 12
    stats = performance_stats(series, periods_per_year=ppy)
    stats["t_stat"] = t_stat(series)
    return {"returns": series, "stats": stats, "freq": freq, "ppy": ppy}


def timing_backtest(
    in_market: pd.Series,
    market_ret: pd.Series,
    cost_bps: float = 5.0,
) -> dict:
    """Market-timing overlay: hold the market when in_market is True (shifted to
    avoid look-ahead), else cash. Compares to buy & hold."""
    pos = in_market.reindex(market_ret.index).ffill().fillna(False).astype(float).shift(1).fillna(0)
    switches = pos.diff().abs().fillna(0)
    strat = pos * market_ret - switches * cost_bps / 1e4
    stats = performance_stats(strat, periods_per_year=252)
    bh = performance_stats(market_ret, periods_per_year=252)
    return {"returns": strat, "stats": stats, "buy_hold": bh,
            "exposure": float(pos.mean())}


def split(series_or_df, cutoff: str):
    """Return (in_sample, out_of_sample) split at cutoff date (exclusive on OOS)."""
    obj = series_or_df.sort_index()
    return obj.loc[:cutoff], obj.loc[cutoff:]
