"""Unattended portfolio monitor — the 'AI keeps it updated' loop.

On each run it: refreshes data, recomputes target weights + valuations, runs a
GSADF bubble safety-check on the market, compares to your current holdings
(data/holdings.json if present), and writes a dated, plain-language update under
reports/updates/. Designed to be driven by a scheduler (see README_AUTOMATION).
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from prediction.analysis import analyze_series
from prediction.config import REPORTS, ROOT
from prediction.indices import market_index
from prediction.portfolio import portfolio_summary, rebalance, target_weights


def _load_holdings() -> dict:
    p = ROOT / "data" / "holdings.json"
    if p.exists():
        return json.loads(p.read_text())
    return {}


def run_monitor(refresh: bool = True) -> Path:
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    if refresh:
        from prediction.data.load import build_adjclose_panel, download_universe
        from prediction.data.fundamentals import fetch_fundamentals
        from prediction.data.load import load_manifest
        from prediction.data.universe import sector_of
        man = download_universe()              # incremental: cached files are reused
        build_adjclose_panel(man)
        try:
            syms = [s for s, m in man.items() if m["usable"] and sector_of(s) != "ETF"]
            fetch_fundamentals(syms)
        except Exception as e:
            print(f"[warn] fundamentals refresh failed, using cache: {e}")

    from prediction.data.load import load_panel
    panel = load_panel()

    # bubble safety check on the market index
    rec = analyze_series("QSE Index", market_index(panel), n_boot=299)
    bubble_now = bool(rec["in_episode_now"] and rec["current_type"] == "bubble")

    weights = target_weights()
    summ = portfolio_summary(weights)
    holdings = _load_holdings()
    rb = rebalance(holdings, weights) if holdings else None

    outdir = REPORTS / "updates"
    outdir.mkdir(parents=True, exist_ok=True)
    out = outdir / f"portfolio_update_{stamp}.md"

    lines = [f"# QSE Portfolio Update — {stamp}", ""]
    lines.append(f"**Market bubble check:** {'⚠️ EXPLOSIVE — review risk' if bubble_now else '✅ no active bubble'} "
                 f"(index GSADF {rec['gsadf']:.2f} vs 95% CV {rec['cv95']:.2f}).")
    lines.append("")
    lines.append(f"**Portfolio:** {summ['n_holdings']} holdings · blended yield "
                 f"**{summ['blended_dividend_yield_%']}%** · weighted P/E {summ['weighted_pe']}.")
    lines.append(f"**Sector mix:** {summ['sector_mix']}")
    lines.append("")
    lines.append("## Target weights")
    lines.append(weights[["ticker", "name", "target_weight_%", "div_yield_%", "pe", "pb"]]
                 .to_markdown(index=False))
    if rb is not None:
        lines.append("")
        lines.append("## Rebalance vs your holdings")
        actionable = rb[rb["action"] != "HOLD"]
        lines.append(actionable.to_markdown(index=False) if len(actionable)
                     else "_Within tolerance — no trades needed._")
    else:
        lines.append("")
        lines.append("_No `data/holdings.json` found — showing targets only. "
                     "Add your current holdings to get rebalance instructions._")
    lines.append("")
    lines.append("> Research, not personalised advice. Execute via your broker; review before trading.")
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {out}")
    print(f"Bubble now: {bubble_now} | yield {summ['blended_dividend_yield_%']}% | holdings {summ['n_holdings']}")
    return out


if __name__ == "__main__":
    run_monitor(refresh=False)
