"""Signal generators. Each returns a daily [date x ticker] DataFrame where a
HIGHER value means a HIGHER expected forward return (reversal signals are negated
so the convention holds everywhere)."""
from __future__ import annotations

import numpy as np
import pandas as pd


def momentum(panel: pd.DataFrame, lookback: int = 252, skip: int = 21) -> pd.DataFrame:
    """Cross-sectional 12-1 momentum: return from t-lookback to t-skip."""
    p = panel.sort_index()
    return (p.shift(skip) / p.shift(lookback)) - 1.0


def reversal(panel: pd.DataFrame, window: int = 21) -> pd.DataFrame:
    """Short-term reversal: negative of the past `window`-day return."""
    p = panel.sort_index()
    return -((p / p.shift(window)) - 1.0)


def low_volatility(panel: pd.DataFrame, window: int = 63) -> pd.DataFrame:
    """Low-volatility anomaly: negative of trailing daily-return std."""
    r = panel.sort_index().pct_change()
    return -r.rolling(window).std()


def max_effect(panel: pd.DataFrame, window: int = 21) -> pd.DataFrame:
    """Lottery/MAX effect: short stocks with the largest recent single-day gain."""
    r = panel.sort_index().pct_change()
    return -r.rolling(window).max()


def momentum_with_skip_variants(panel: pd.DataFrame) -> dict[str, pd.DataFrame]:
    return {
        "mom_12_1": momentum(panel, 252, 21),
        "mom_6_1": momentum(panel, 126, 21),
        "rev_1m": reversal(panel, 21),
        "rev_1w": reversal(panel, 5),
        "lowvol_63": low_volatility(panel, 63),
        "max21": max_effect(panel, 21),
    }
