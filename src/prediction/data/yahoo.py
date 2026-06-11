"""Yahoo Finance chart-API fetcher for QSE tickers (no third-party dependency).

Pulls daily OHLCV + adjusted close as a tidy DataFrame. Uses explicit
period1/period2 unix timestamps so Yahoo returns *true daily* granularity
(passing range=max silently coarsens to monthly).
"""
from __future__ import annotations

import time
from datetime import datetime, timezone

import pandas as pd
import requests

from prediction.config import USER_AGENT, YAHOO_HOSTS


def _to_unix(d: str | datetime) -> int:
    if isinstance(d, str):
        d = datetime.fromisoformat(d)
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return int(d.timestamp())


def fetch_chart(
    symbol: str,
    start: str | datetime = "2008-01-01",
    end: str | datetime | None = None,
    interval: str = "1d",
    retries: int = 3,
    pause: float = 0.6,
) -> pd.DataFrame:
    """Fetch a single symbol's history. Returns an empty DataFrame on failure.

    Columns: open, high, low, close, adjclose, volume; DatetimeIndex named 'date'.
    """
    end = end or datetime.now(timezone.utc)
    params = {
        "period1": _to_unix(start),
        "period2": _to_unix(end),
        "interval": interval,
        "includeAdjustedClose": "true",
        "events": "div,splits",
    }
    headers = {"User-Agent": USER_AGENT}
    last_err: Exception | None = None

    for attempt in range(retries):
        host = YAHOO_HOSTS[attempt % len(YAHOO_HOSTS)]
        url = f"{host}/v8/finance/chart/{symbol}"
        try:
            r = requests.get(url, params=params, headers=headers, timeout=30)
            if r.status_code == 404:
                return pd.DataFrame()  # symbol does not exist — caller skips it
            r.raise_for_status()
            payload = r.json()["chart"]
            if payload.get("error"):
                return pd.DataFrame()
            result = payload["result"]
            if not result:
                return pd.DataFrame()
            return _parse(result[0])
        except Exception as e:  # network / json / schema hiccup — retry with failover host
            last_err = e
            time.sleep(pause * (attempt + 1))
    print(f"  [warn] {symbol}: fetch failed after {retries} tries: {last_err}")
    return pd.DataFrame()


def _parse(node: dict) -> pd.DataFrame:
    ts = node.get("timestamp")
    if not ts:
        return pd.DataFrame()
    quote = node["indicators"]["quote"][0]
    adj = node["indicators"].get("adjclose", [{}])[0].get("adjclose")
    idx = pd.to_datetime(ts, unit="s", utc=True).tz_convert(None).normalize()
    df = pd.DataFrame(
        {
            "open": quote.get("open"),
            "high": quote.get("high"),
            "low": quote.get("low"),
            "close": quote.get("close"),
            "adjclose": adj if adj is not None else quote.get("close"),
            "volume": quote.get("volume"),
        },
        index=idx,
    )
    df.index.name = "date"
    df = df[~df.index.duplicated(keep="last")]
    # drop rows with no close at all; keep partial OHLC otherwise
    df = df[df["close"].notna() | df["adjclose"].notna()]
    return df.sort_index()
