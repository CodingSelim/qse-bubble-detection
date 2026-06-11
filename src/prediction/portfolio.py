"""Strategic QSE portfolio builder + rebalancer (the 'set and sit back' engine).

Generates target weights for a curated set of liquid large-caps by blending the
validated factor score (momentum + income) with an income tilt and a macro-
beneficiary boost (North Field LNG + the 2026 foreign-ownership opening). Produces
rebalance instructions vs your current holdings and a plain-language summary so a
schedule can run it unattended.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from prediction.config import RESULTS
from prediction.data.fundamentals import load_fundamentals
from prediction.data.universe import name_of, sector_of
from prediction.factors import _zscore_rows, characteristics

# Curated deployable universe (liquid large-caps) + macro tilt (LNG / foreign-flow beneficiaries).
ELIGIBLE = {
    "QNBK.QA": 1.25,  # foreign-ownership re-rating, largest/safest
    "IQCD.QA": 1.20,  # North Field LNG / petrochem
    "QGTS.QA": 1.20,  # Nakilat — ships the LNG
    "MPHC.QA": 1.10,  # petrochem, LNG-linked
    "QEWS.QA": 1.10,  # utility / infrastructure income
    "QAMC.QA": 1.05,  # energy-linked
    "QIBK.QA": 1.10,  # bank, foreign-flow
    "CBQK.QA": 1.05,  # deep value + income
    "QIIK.QA": 1.00,
    "MARK.QA": 1.00,
    "QFLS.QA": 1.00,  # income
    "BRES.QA": 0.95,  # deep value / yield, real estate (cyclical)
}
MAX_WEIGHT = 0.15
MIN_WEIGHT = 0.04


def target_weights() -> pd.DataFrame:
    chars, adj = characteristics()
    fund = load_fundamentals()
    elig = [t for t in ELIGIBLE if t in adj.columns]

    # latest factor z-scores across the eligible set
    z = {k: _zscore_rows(v[elig]).iloc[-1] for k, v in chars.items()}
    factor = (0.45 * z["momentum"] + 0.35 * z["income"] + 0.20 * z["reversal"]).fillna(0)
    yld = fund["dividend_yield"].reindex(elig).fillna(fund["dividend_yield"].median())
    income_z = (yld - yld.mean()) / yld.std()
    macro = pd.Series({t: ELIGIBLE[t] for t in elig})

    score = (0.55 * factor + 0.45 * income_z)
    raw = (score - score.min() + 0.6) * macro       # strictly positive, macro-tilted
    w = (raw / raw.sum()).clip(upper=MAX_WEIGHT)
    # iterate to respect the cap then renormalise
    for _ in range(20):
        w = w / w.sum()
        over = w > MAX_WEIGHT
        if not over.any():
            break
        excess = (w[over] - MAX_WEIGHT).sum()
        w[over] = MAX_WEIGHT
        under = ~over
        w[under] += excess * (w[under] / w[under].sum())
    w = (w / w.sum()).clip(lower=MIN_WEIGHT)
    w = w / w.sum()

    out = pd.DataFrame({
        "ticker": elig,
        "name": [name_of(t) for t in elig],
        "sector": [sector_of(t) for t in elig],
        "target_weight_%": (w.reindex(elig).values * 100).round(1),
        "div_yield_%": (yld.values * 100).round(1),
        "pe": fund["trailing_pe"].reindex(elig).round(1).values,
        "pb": fund["price_to_book"].reindex(elig).round(2).values,
    }).sort_values("target_weight_%", ascending=False).reset_index(drop=True)
    out.to_csv(RESULTS / "target_portfolio.csv", index=False)
    return out


def portfolio_summary(weights: pd.DataFrame) -> dict:
    w = weights["target_weight_%"] / 100
    blended_yield = float((w * weights["div_yield_%"] / 100).sum() * 100)
    sectors = weights.groupby("sector").apply(
        lambda d: float((d["target_weight_%"]).sum()), include_groups=False).sort_values(ascending=False)
    return {
        "n_holdings": len(weights),
        "blended_dividend_yield_%": round(blended_yield, 2),
        "weighted_pe": round(float((w * weights["pe"]).sum()), 1),
        "sector_mix": {k: round(v, 1) for k, v in sectors.items()},
    }


def rebalance(current: dict[str, float], weights: pd.DataFrame, band: float = 3.0) -> pd.DataFrame:
    """Compare current holdings (ticker->%) to target; flag trades beyond a drift band."""
    tgt = dict(zip(weights["ticker"], weights["target_weight_%"]))
    tickers = sorted(set(tgt) | set(current))
    rows = []
    for t in tickers:
        cw, tw = current.get(t, 0.0), tgt.get(t, 0.0)
        drift = tw - cw
        action = "HOLD"
        if abs(drift) >= band:
            action = "BUY" if drift > 0 else "TRIM"
        if tw == 0 and cw > 0:
            action = "SELL (exit)"
        rows.append({"ticker": t, "name": name_of(t), "current_%": round(cw, 1),
                     "target_%": round(tw, 1), "drift_%": round(drift, 1), "action": action})
    return pd.DataFrame(rows).sort_values("drift_%", key=lambda s: s.abs(), ascending=False)


if __name__ == "__main__":
    pd.set_option("display.width", 200)
    w = target_weights()
    print("=== STRATEGIC QSE PORTFOLIO (target weights) ===")
    print(w.to_string(index=False))
    s = portfolio_summary(w)
    print(f"\nHoldings: {s['n_holdings']} | blended yield: {s['blended_dividend_yield_%']}% | wtd P/E: {s['weighted_pe']}")
    print("Sector mix:", s["sector_mix"])
