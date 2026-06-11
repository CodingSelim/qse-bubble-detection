"""Overnight vs intraday return decomposition — testing one of finance's most
robust anomalies on the QSE.

Each day's total return splits into:
  overnight = open[t] / close[t-1] - 1     (hold from prior close to open)
  intraday  = close[t] / open[t]   - 1     (hold from open to close)
In most world markets nearly all the equity premium accrues OVERNIGHT while the
intraday session is flat-to-negative. If that holds on the QSE, the rule is:
own it close-to-open, avoid the session.

Dividend/split ex-days are removed from the overnight leg (an ex-dividend gap is
not a tradeable overnight loss), using the adjclose/close factor change.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from prediction.config import RAW, RESULTS
from prediction.data.load import load_manifest
from prediction.metrics import performance_stats, t_stat


def _legs(sym: str) -> pd.DataFrame | None:
    path = RAW / f"{sym}.parquet"
    if not path.exists():
        return None
    df = pd.read_parquet(path)[["open", "close", "adjclose"]].dropna()
    if len(df) < 250:
        return None
    f = (df["adjclose"] / df["close"])
    ex_day = (f / f.shift(1) - 1).abs() > 1e-6  # dividend/split between t-1 and t
    overnight = df["open"] / df["close"].shift(1) - 1
    overnight[ex_day] = np.nan                  # drop contaminated overnight gaps
    intraday = df["close"] / df["open"] - 1
    total = df["adjclose"] / df["adjclose"].shift(1) - 1
    return pd.DataFrame({"overnight": overnight, "intraday": intraday, "total": total})


def decompose_universe() -> dict[str, pd.DataFrame]:
    man = load_manifest()
    out = {}
    for sym, meta in man.items():
        if not meta.get("usable"):
            continue
        legs = _legs(sym)
        if legs is not None:
            out[sym] = legs
    return out


def market_legs(legs: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Equal-weight 'buy everything' portfolio for each leg (avg across stocks/day)."""
    on = pd.DataFrame({s: d["overnight"] for s, d in legs.items()}).mean(axis=1)
    intr = pd.DataFrame({s: d["intraday"] for s, d in legs.items()}).mean(axis=1)
    tot = pd.DataFrame({s: d["total"] for s, d in legs.items()}).mean(axis=1)
    return pd.DataFrame({"overnight": on, "intraday": intr, "total": tot}).dropna()


def summarize(legs_df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for leg in ["overnight", "intraday", "total"]:
        r = legs_df[leg].dropna()
        st = performance_stats(r, periods_per_year=252)
        rows.append({
            "leg": leg,
            "mean_bps": round(r.mean() * 1e4, 2),
            "ann_return_%": round(((1 + r).prod() ** (252 / len(r)) - 1) * 100, 1),
            "sharpe": round(st["sharpe"], 2),
            "hit_%": round(st["hit"] * 100, 1),
            "t_stat": round(t_stat(r), 2),
        })
    return pd.DataFrame(rows)


def per_stock_table(legs: dict[str, pd.DataFrame]) -> pd.DataFrame:
    rows = []
    for s, d in legs.items():
        on, intr = d["overnight"].dropna(), d["intraday"].dropna()
        rows.append({
            "ticker": s,
            "overnight_ann_%": round(((1 + on).prod() ** (252 / len(on)) - 1) * 100, 1),
            "intraday_ann_%": round(((1 + intr).prod() ** (252 / len(intr)) - 1) * 100, 1),
            "overnight_t": round(t_stat(on), 2),
            "intraday_t": round(t_stat(intr), 2),
        })
    return pd.DataFrame(rows).sort_values("overnight_ann_%", ascending=False)


def run() -> dict:
    legs = decompose_universe()
    mkt = market_legs(legs)
    full = summarize(mkt)
    is_ = summarize(mkt.loc[:"2020-01-01"])
    oos = summarize(mkt.loc["2020-01-01":])
    per = per_stock_table(legs)
    per.to_csv(RESULTS / "overnight_per_stock.csv", index=False)
    full.to_csv(RESULTS / "overnight_summary.csv", index=False)
    return {"market": mkt, "full": full, "is": is_, "oos": oos, "per_stock": per}


if __name__ == "__main__":
    pd.set_option("display.width", 200)
    out = run()
    print("=== QSE OVERNIGHT vs INTRADAY (equal-weight, full sample 2010-2026) ===")
    print(out["full"].to_string(index=False))
    print("\n--- in-sample <=2019 ---"); print(out["is"].to_string(index=False))
    print("\n--- out-of-sample >=2020 ---"); print(out["oos"].to_string(index=False))
    print("\n=== Per-stock (top/bottom overnight) ===")
    print(out["per_stock"].head(8).to_string(index=False))
    print("...")
    print(out["per_stock"].tail(4).to_string(index=False))
