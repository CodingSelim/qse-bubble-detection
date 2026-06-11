"""Project paths and shared configuration."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
RAW = DATA / "raw"
PROCESSED = DATA / "processed"
RESULTS = DATA / "results"
REPORTS = ROOT / "reports"

for _p in (RAW, PROCESSED, RESULTS, REPORTS):
    _p.mkdir(parents=True, exist_ok=True)

# Data window
START = "2008-01-01"

# Yahoo chart endpoints (failover)
YAHOO_HOSTS = (
    "https://query1.finance.yahoo.com",
    "https://query2.finance.yahoo.com",
)
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
)
