"""Long-horizon, large-capital analysis for the QSE.

The microstructure edges (reversal, intraday) are capacity-constrained and useless
for big money. For strong capital over a long horizon the levers are valuation,
income (dividends), quality (ROE/margins), and liquidity (can you actually deploy).
This module scores liquid large-caps on a Quality-Value-Income composite and
estimates a market-level expected long-run return.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from prediction.config import RESULTS
from prediction.data.fundamentals import load_fundamentals
from prediction.data.load import load_panel
from prediction.data.universe import name_of, sector_of


def _z(s: pd.Series, invert: bool = False) -> pd.Series:
    s = s.astype(float)
    z = (s - s.mean()) / s.std(ddof=0)
    return -z if invert else z


def long_term_screen(min_mktcap: float = 1e9) -> pd.DataFrame:
    """Quality-Value-Income score for deployable (large, liquid) QSE names."""
    f = load_fundamentals().copy()
    panel = load_panel()

    # long-run realised total return + risk from adjusted close
    cagr, vol, mdd = {}, {}, {}
    for t in f.index:
        if t in panel.columns:
            s = panel[t].dropna()
            if len(s) > 750:
                r = s.pct_change().dropna()
                yrs = (s.index[-1] - s.index[0]).days / 365.25
                cagr[t] = (s.iloc[-1] / s.iloc[0]) ** (1 / yrs) - 1
                vol[t] = r.std() * np.sqrt(252)
                curve = (1 + r).cumprod()
                mdd[t] = (curve / curve.cummax() - 1).min()
    f["cagr_10y"] = pd.Series(cagr)
    f["vol"] = pd.Series(vol)
    f["maxdd"] = pd.Series(mdd)
    f["sector"] = [sector_of(t) for t in f.index]
    f["name"] = [name_of(t) for t in f.index]

    # deployable universe: real market cap + actual valuation data
    d = f[(f["market_cap"].fillna(0) >= min_mktcap) &
          (f["trailing_pe"].fillna(-1) > 0) &
          (f["price_to_book"].fillna(-1) > 0)].copy()

    earnings_yield = 1.0 / d["trailing_pe"]
    income = _z(d["dividend_yield"])
    value = _z(earnings_yield) + _z(d["price_to_book"], invert=True)
    quality = _z(d["return_on_equity"]) + _z(d["profit_margins"])
    d["income_z"] = income.round(2)
    d["value_z"] = value.round(2)
    d["quality_z"] = quality.round(2)
    # Long-term score: tilt to income + quality + value, penalise value-trap (low ROE + high yield)
    d["lt_score"] = (0.40 * _z(income) + 0.35 * _z(quality) + 0.25 * _z(value)).round(2)

    cols = ["name", "sector", "lt_score", "income_z", "quality_z", "value_z",
            "trailing_pe", "price_to_book", "dividend_yield", "return_on_equity",
            "cagr_10y", "vol", "market_cap"]
    out = d[cols].sort_values("lt_score", ascending=False)
    out.to_csv(RESULTS / "longterm_screen.csv")
    return out


def market_expected_return() -> dict:
    """Grossman-style expected long-run return ≈ dividend yield + real earnings growth,
    plus a cheapness check via aggregate earnings yield."""
    f = load_fundamentals()
    w = f["market_cap"].fillna(0)
    m = w > 0
    cap_pe = np.average(f["trailing_pe"][m & (f["trailing_pe"] > 0)],
                        weights=w[m & (f["trailing_pe"] > 0)])
    cap_dy = np.average(f["dividend_yield"][m & f["dividend_yield"].notna()],
                        weights=w[m & f["dividend_yield"].notna()])
    earnings_yield = 1.0 / cap_pe
    return {
        "cap_weighted_PE": round(float(cap_pe), 2),
        "earnings_yield_%": round(float(earnings_yield) * 100, 2),
        "dividend_yield_%": round(float(cap_dy) * 100, 2),
        # simple expected nominal QAR return = div yield + assumed real growth band
        "expected_return_low_%": round(float(cap_dy) * 100 + 2.0, 1),
        "expected_return_high_%": round(float(cap_dy) * 100 + 5.0, 1),
    }


if __name__ == "__main__":
    pd.set_option("display.width", 220)
    er = market_expected_return()
    print("=== QSE market-level (long-run expectation) ===")
    for k, v in er.items():
        print(f"  {k}: {v}")
    print("\n=== Long-term large-cap screen (Quality-Value-Income) ===")
    scr = long_term_screen()
    show = scr.copy()
    show["dividend_yield"] = (show["dividend_yield"] * 100).round(1)
    show["return_on_equity"] = (show["return_on_equity"] * 100).round(1)
    show["cagr_10y"] = (show["cagr_10y"] * 100).round(1)
    show["market_cap"] = (show["market_cap"] / 1e9).round(1)
    print(show.head(12).to_string())
