"""Edge discovery with strict in-sample / out-of-sample validation.

A candidate is only an 'edge' if it is profitable and statistically meaningful
in-sample (<=2019) AND survives out-of-sample (>=2020) net of costs. Everything
tested is reported — winners and losers — so we don't cherry-pick.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from prediction.backtest import cross_sectional_backtest, daily_returns, split, timing_backtest
from prediction.calendar_effects import ramadan_mask, seasonal_report
from prediction.config import RESULTS
from prediction.data.load import load_panel
from prediction.indices import market_index
from prediction.metrics import performance_stats, t_stat
from prediction.signals import momentum_with_skip_variants

OOS_CUTOFF = "2020-01-01"


def _split_stats(ret: pd.Series, ppy: int) -> dict:
    is_, oos = split(ret, OOS_CUTOFF)
    si, so = performance_stats(is_, ppy), performance_stats(oos, ppy)
    return {
        "sharpe_IS": round(si["sharpe"], 2), "cagr_IS": round(si["cagr"] * 100, 1),
        "sharpe_OOS": round(so["sharpe"], 2), "cagr_OOS": round(so["cagr"] * 100, 1),
        "maxdd_OOS": round(so["maxdd"] * 100, 1),
        "t_IS": round(t_stat(is_), 2), "t_OOS": round(t_stat(oos), 2),
    }


def run_discovery(freq: str = "W-FRI", cost_bps: float = 15.0) -> dict:
    panel = load_panel()
    mkt = market_index(panel)
    mkt_ret = mkt.pct_change().dropna()
    signals = momentum_with_skip_variants(panel)

    rows = []
    curves = {}
    for name, sig in signals.items():
        for mode, ls in [("L/S", True), ("LongOnly", False)]:
            bt = cross_sectional_backtest(sig, panel, freq=freq, long_short=ls, cost_bps=cost_bps)
            rec = {"strategy": f"{name}|{mode}", "n": bt["stats"]["n"],
                   "sharpe_full": round(bt["stats"]["sharpe"], 2)}
            rec.update(_split_stats(bt["returns"], bt["ppy"]))
            rows.append(rec)
            curves[rec["strategy"]] = bt["returns"]

    # Ramadan timing: hold market only during Ramadan vs buy&hold
    ram = ramadan_mask(mkt_ret.index)
    ram_bt = timing_backtest(pd.Series(ram.values, index=mkt_ret.index), mkt_ret, cost_bps=5)
    # Ramadan long/cash daily strategy stats split
    ram_strat = pd.Series(np.where(ram.shift(1).fillna(False).values, mkt_ret.values, 0.0),
                          index=mkt_ret.index)
    ram_row = {"strategy": "Ramadan-long/cash", "n": int((ram_strat != 0).sum()),
               "sharpe_full": round(performance_stats(ram_strat)["sharpe"], 2)}
    ram_row.update(_split_stats(ram_strat, 252))
    rows.append(ram_row)
    curves["Ramadan-long/cash"] = ram_strat

    table = pd.DataFrame(rows)
    table.to_csv(RESULTS / "edge_discovery.csv", index=False)

    # Seasonality effect report (in-sample and OOS)
    is_ret, oos_ret = split(mkt_ret, OOS_CUTOFF)
    seas_is = seasonal_report(is_ret)
    seas_oos = seasonal_report(oos_ret)
    seas_is.to_csv(RESULTS / "seasonality_IS.csv", index=False)
    seas_oos.to_csv(RESULTS / "seasonality_OOS.csv", index=False)

    return {"table": table, "seasonality_IS": seas_is, "seasonality_OOS": seas_oos,
            "curves": curves, "ramadan_timing": ram_bt}


if __name__ == "__main__":
    out = run_discovery()
    pd.set_option("display.width", 220)
    print("=== EDGE DISCOVERY (IS <=2019 vs OOS >=2020, net of costs) ===")
    print(out["table"].to_string(index=False))
    print("\n=== SEASONALITY (in-sample) ===")
    print(out["seasonality_IS"].to_string(index=False))
    print("\n=== SEASONALITY (out-of-sample) ===")
    print(out["seasonality_OOS"].to_string(index=False))
