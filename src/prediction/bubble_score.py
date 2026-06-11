"""Combined bubble-risk score: fuse PSY dynamics with valuation levels.

A genuine bubble needs BOTH explosive price dynamics AND stretched valuation. We
score each constituent on a 0-100 scale combining:
  - dynamics: GSADF exceedance over its 95% critical value, and whether an episode
    is currently active;
  - valuation: P/E, P/B, and dividend yield relative to the cross-section.
This is a transparent screen, not a trading signal.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def _pct_rank(s: pd.Series, invert: bool = False) -> pd.Series:
    r = s.rank(pct=True)
    return (1 - r) if invert else r


def bubble_scores(summary: pd.DataFrame, fundamentals: pd.DataFrame) -> pd.DataFrame:
    """Build a per-ticker bubble-risk table from the PSY summary + fundamentals.

    `summary` rows whose name starts with a ticker like 'QNBK.QA ...' are matched
    to fundamentals by that ticker.
    """
    df = summary.copy()
    df["ticker"] = df["name"].str.split().str[0]
    df = df[df["ticker"].str.endswith(".QA")]
    df = df.merge(fundamentals, left_on="ticker", right_index=True, how="left")

    # Dynamics component (0..1): GSADF exceedance, capped; +bonus if active bubble now
    exceed = (df["gsadf"] - df["cv95"]).clip(lower=0)
    dyn = _pct_rank(exceed)
    active = ((df["in_episode_now"]) & (df["current_type"] == "bubble")).astype(float)
    dynamics = (0.8 * dyn + 0.2 * active).clip(0, 1)

    # Valuation component (0..1): rich P/E, rich P/B, low yield => higher
    pe = _pct_rank(df["trailing_pe"].where(df["trailing_pe"] > 0))
    pb = _pct_rank(df["price_to_book"].where(df["price_to_book"] > 0))
    dy = _pct_rank(df["dividend_yield"], invert=True)
    valuation = pd.concat([pe, pb, dy], axis=1).mean(axis=1)

    df["dynamics_score"] = (100 * dynamics).round(1)
    df["valuation_score"] = (100 * valuation).round(1)
    df["bubble_score"] = (100 * np.sqrt(dynamics.fillna(0) * valuation.fillna(0))).round(1)
    cols = [
        "ticker", "bubble_score", "dynamics_score", "valuation_score",
        "gsadf", "cv95", "significant_95", "in_episode_now",
        "trailing_pe", "price_to_book", "dividend_yield",
    ]
    return df[cols].sort_values("bubble_score", ascending=False).reset_index(drop=True)
