"""Construct market and sector indices from the constituent panel.

Without official index weights we build transparent equal-weight indices: each
constituent is normalised to 1.0 at its first valid date, and the index is the
mean of normalised prices across members on each date (rebalanced daily). This is
a standard, reproducible proxy for breadth-driven exuberance and lets us test the
market and each sector for explosive behaviour.
"""
from __future__ import annotations

import pandas as pd

from prediction.data.universe import sector_of


def _equal_weight(prices: pd.DataFrame) -> pd.Series:
    if prices.empty:
        return pd.Series(dtype=float)
    base = prices.apply(lambda s: s[s.first_valid_index()] if s.first_valid_index() is not None else pd.NA)
    norm = prices.divide(base)
    return norm.mean(axis=1).dropna()


def market_index(panel: pd.DataFrame, exclude_sectors=("ETF",)) -> pd.Series:
    cols = [c for c in panel.columns if sector_of(c) not in exclude_sectors]
    return _equal_weight(panel[cols])


def sector_indices(panel: pd.DataFrame, min_members: int = 2, exclude=("ETF",)) -> dict[str, pd.Series]:
    sectors: dict[str, list[str]] = {}
    for c in panel.columns:
        sec = sector_of(c)
        if sec in exclude:
            continue
        sectors.setdefault(sec, []).append(c)
    out = {}
    for sec, members in sectors.items():
        if len(members) >= min_members:
            out[sec] = _equal_weight(panel[members])
    return out


def index_members(panel: pd.DataFrame, exclude=("ETF",)) -> dict[str, list[str]]:
    sectors: dict[str, list[str]] = {}
    for c in panel.columns:
        sec = sector_of(c)
        if sec in exclude:
            continue
        sectors.setdefault(sec, []).append(c)
    return sectors
