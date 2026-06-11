"""Stress-test the short-term reversal edge: costs, liquidity, parameters.

A reversal strategy that dies at realistic costs or only works in untradeable
microcaps is not an edge. This module attacks the signal on every front and
reports whether it survives out-of-sample.
"""
from __future__ import annotations

import pandas as pd

from prediction.backtest import cross_sectional_backtest, split
from prediction.config import RAW, RESULTS
from prediction.data.load import load_manifest, load_panel
from prediction.metrics import performance_stats, t_stat
from prediction.signals import reversal

OOS_CUTOFF = "2020-01-01"


def liquid_universe(panel: pd.DataFrame, top_n: int = 20) -> list[str]:
    """Top-N most liquid names by median daily dollar volume (price * volume)."""
    man = load_manifest()
    dvol = {}
    for sym in panel.columns:
        path = RAW / f"{sym}.parquet"
        if not path.exists():
            continue
        df = pd.read_parquet(path)
        if "volume" in df and "close" in df:
            dv = (df["close"] * df["volume"]).median()
            if pd.notna(dv):
                dvol[sym] = dv
    ranked = sorted(dvol, key=dvol.get, reverse=True)
    return ranked[:top_n]


def _row(label, bt):
    is_, oos = split(bt["returns"], OOS_CUTOFF)
    si, so = performance_stats(is_, bt["ppy"]), performance_stats(oos, bt["ppy"])
    return {
        "variant": label,
        "sharpe_IS": round(si["sharpe"], 2), "cagr_IS%": round(si["cagr"] * 100, 1),
        "sharpe_OOS": round(so["sharpe"], 2), "cagr_OOS%": round(so["cagr"] * 100, 1),
        "maxdd_OOS%": round(so["maxdd"] * 100, 1), "t_OOS": round(t_stat(oos), 2),
    }


def run_robustness() -> pd.DataFrame:
    panel = load_panel()
    liq = liquid_universe(panel, top_n=20)
    rows = []

    # 1) Cost stress (long-only quintile reversal, weekly, full universe)
    sig = reversal(panel, 5)
    for cost in [0, 15, 30, 50, 75]:
        bt = cross_sectional_backtest(sig, panel, freq="W-FRI", long_short=False, cost_bps=cost)
        rows.append({"test": "cost", **_row(f"cost={cost}bps", bt)})

    # 2) Liquidity: restrict to top-20 liquid names (cost 30bps)
    sig_l = reversal(panel[liq], 5)
    bt = cross_sectional_backtest(sig_l, panel[liq], freq="W-FRI", long_short=False,
                                  cost_bps=30, min_names=6)
    rows.append({"test": "liquidity", **_row("top20-liquid cost=30", bt)})

    # 3) Parameter sensitivity: reversal lookback (full universe, cost 30bps)
    for w in [3, 5, 10, 21]:
        bt = cross_sectional_backtest(reversal(panel, w), panel, freq="W-FRI",
                                      long_short=False, cost_bps=30)
        rows.append({"test": "lookback", **_row(f"rev_{w}d cost=30", bt)})

    # 4) Portfolio concentration: decile vs quintile vs tercile (cost 30bps)
    for q in [0.1, 0.2, 0.33]:
        bt = cross_sectional_backtest(sig, panel, freq="W-FRI", long_short=False,
                                      cost_bps=30, quantile=q)
        rows.append({"test": "concentration", **_row(f"q={q} cost=30", bt)})

    # 5) Monthly rebalance (lower turnover) — does the effect need weekly churn?
    bt = cross_sectional_backtest(reversal(panel, 21), panel, freq="ME",
                                  long_short=False, cost_bps=30)
    rows.append({"test": "monthly", **_row("rev_1m monthly cost=30", bt)})

    table = pd.DataFrame(rows)
    table.to_csv(RESULTS / "reversal_robustness.csv", index=False)
    return table


if __name__ == "__main__":
    pd.set_option("display.width", 200)
    print(run_robustness().to_string(index=False))
