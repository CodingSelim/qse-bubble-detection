"""The reversal edge, made concrete: equity curve + the live current portfolio.

This packages the one signal that survived out-of-sample validation into (a) a
plotted equity curve vs the market, and (b) the actual basket the rule selects on
the latest data — the live, reproducible 'prediction'.
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from prediction.backtest import cross_sectional_backtest, split
from prediction.config import REPORTS, RESULTS
from prediction.data.load import load_panel
from prediction.data.universe import name_of
from prediction.indices import market_index
from prediction.signals import reversal


def current_portfolio(panel: pd.DataFrame, window: int = 5, quantile: float = 0.2) -> pd.DataFrame:
    """The names the reversal rule would buy on the most recent date (recent losers)."""
    sig = reversal(panel, window).dropna(how="all")
    last = sig.iloc[-1].dropna()
    k = max(1, int(np.floor(len(last) * quantile)))
    # signal = -(past return); HIGHEST signal = biggest recent LOSER = what we buy
    # (matches the backtest, which longs ranked.index[-k:])
    picks = last.sort_values().index[-k:]
    asof = sig.index[-1].date().isoformat()
    rows = []
    for t in picks:
        recent = (panel[t].iloc[-1] / panel[t].iloc[-1 - window] - 1) * 100
        rows.append({"ticker": t, "name": name_of(t), "asof": asof,
                     "past_5d_return_%": round(float(recent), 2)})
    return pd.DataFrame(rows)


def equity_curve(freq: str = "W-FRI", cost_bps: float = 15.0, window: int = 5) -> dict:
    panel = load_panel()
    bt = cross_sectional_backtest(reversal(panel, window), panel, freq=freq,
                                  long_short=False, cost_bps=cost_bps)
    strat = bt["returns"]
    mkt = market_index(panel).resample(freq).last().pct_change().reindex(strat.index)

    fig, ax = plt.subplots(figsize=(12, 6))
    ax.plot(strat.index, (1 + strat).cumprod(), label=f"Weekly reversal (long-only, {cost_bps:.0f}bps)",
            color="#1f3b73", lw=1.4)
    ax.plot(mkt.index, (1 + mkt.fillna(0)).cumprod(), label="QSE equal-weight market",
            color="#7f7f7f", lw=1.2, ls="--")
    ax.axvline(pd.Timestamp("2020-01-01"), color="#d62728", ls=":", lw=1)
    ax.text(pd.Timestamp("2020-02-01"), ax.get_ylim()[1] * 0.9, "out-of-sample →", color="#d62728", fontsize=9)
    ax.set_yscale("log")
    ax.set_ylabel("growth of 1 (log)")
    ax.set_title("QSE short-term reversal edge vs market — IS/OOS")
    ax.legend(loc="upper left")
    fig.tight_layout()
    out = REPORTS / "edge_reversal_equity.png"
    fig.savefig(out, dpi=120)
    plt.close(fig)

    is_, oos = split(strat, "2020-01-01")
    port = current_portfolio(panel, window)
    port.to_csv(RESULTS / "current_reversal_portfolio.csv", index=False)
    return {"chart": str(out), "is": is_, "oos": oos, "portfolio": port}


if __name__ == "__main__":
    out = equity_curve()
    print("Chart:", out["chart"])
    print("\n=== Live reversal basket (buy this week's losers) ===")
    print(out["portfolio"].to_string(index=False))
