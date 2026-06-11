"""Current valuation fundamentals from Yahoo quoteSummary (cookie+crumb auth).

A speculative bubble usually shows up as stretched valuation (high P/E, high P/B,
compressed dividend yield) on top of explosive price action. The PSY test catches
the explosive *dynamics*; these fundamentals catch the *level*. Together they
distinguish a genuine bubble from a cheap market that merely rallied.
"""
from __future__ import annotations

import json
import time

import pandas as pd
import requests

from prediction.config import PROCESSED, USER_AGENT

_MODULES = "summaryDetail,defaultKeyStatistics,financialData,price"


def _session() -> tuple[requests.Session, str]:
    s = requests.Session()
    s.headers.update({"User-Agent": USER_AGENT})
    try:
        s.get("https://fc.yahoo.com/", timeout=15)
    except Exception:
        pass
    s.get("https://finance.yahoo.com/quote/QNBK.QA", timeout=20)
    crumb = s.get("https://query2.finance.yahoo.com/v1/test/getcrumb", timeout=15).text
    if not crumb or "<" in crumb:
        raise RuntimeError("failed to obtain Yahoo crumb")
    return s, crumb


def _raw(node: dict, section: str, key: str):
    v = node.get(section, {}).get(key, {})
    return v.get("raw") if isinstance(v, dict) else v


def fetch_fundamentals(tickers: list[str], pause: float = 0.3) -> pd.DataFrame:
    """Fetch current valuation snapshot for each ticker. Robust to per-ticker failure."""
    s, crumb = _session()
    rows = []
    for i, sym in enumerate(tickers, 1):
        rec = {"ticker": sym}
        try:
            r = s.get(
                f"https://query2.finance.yahoo.com/v10/finance/quoteSummary/{sym}",
                params={"modules": _MODULES, "crumb": crumb}, timeout=20,
            )
            if r.status_code == 200:
                res = r.json().get("quoteSummary", {}).get("result")
                if res:
                    d = res[0]
                    rec.update(
                        trailing_pe=_raw(d, "summaryDetail", "trailingPE"),
                        forward_pe=_raw(d, "summaryDetail", "forwardPE"),
                        price_to_book=_raw(d, "defaultKeyStatistics", "priceToBook"),
                        dividend_yield=_raw(d, "summaryDetail", "dividendYield"),
                        trailing_eps=_raw(d, "defaultKeyStatistics", "trailingEps"),
                        return_on_equity=_raw(d, "financialData", "returnOnEquity"),
                        market_cap=_raw(d, "price", "marketCap"),
                        profit_margins=_raw(d, "defaultKeyStatistics", "profitMargins"),
                    )
        except Exception as e:
            rec["error"] = str(e)
        rows.append(rec)
        if i % 10 == 0:
            print(f"  fundamentals {i}/{len(tickers)}")
        time.sleep(pause)
    df = pd.DataFrame(rows).set_index("ticker")
    df.to_parquet(PROCESSED / "fundamentals.parquet")
    return df


def load_fundamentals() -> pd.DataFrame:
    return pd.read_parquet(PROCESSED / "fundamentals.parquet")
