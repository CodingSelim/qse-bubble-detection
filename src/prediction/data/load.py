"""Download, cache, and assemble the QSE dataset as parquet panels."""
from __future__ import annotations

import json
import time

import pandas as pd

from prediction.config import PROCESSED, RAW, START
from prediction.data.universe import CANDIDATES, INDEX_PROXY, name_of, sector_of
from prediction.data.yahoo import fetch_chart


def download_symbol(symbol: str, force: bool = False) -> pd.DataFrame:
    """Fetch one symbol, cache to data/raw/<symbol>.parquet."""
    path = RAW / f"{symbol}.parquet"
    if path.exists() and not force:
        return pd.read_parquet(path)
    df = fetch_chart(symbol, start=START)
    if not df.empty:
        df.to_parquet(path)
    return df


def download_universe(force: bool = False, pause: float = 0.4) -> dict:
    """Download index proxy + all candidate constituents; return a manifest dict."""
    manifest: dict[str, dict] = {}
    symbols = [INDEX_PROXY] + [s for s in CANDIDATES if s != INDEX_PROXY]
    for i, sym in enumerate(symbols, 1):
        df = download_symbol(sym, force=force)
        ok = not df.empty and df["adjclose"].notna().sum() >= 250  # >= ~1yr of data
        manifest[sym] = {
            "name": name_of(sym),
            "sector": sector_of(sym),
            "rows": int(len(df)),
            "nonnull_close": int(df["adjclose"].notna().sum()) if not df.empty else 0,
            "start": str(df.index.min().date()) if not df.empty else None,
            "end": str(df.index.max().date()) if not df.empty else None,
            "usable": bool(ok),
        }
        flag = "OK " if ok else "skip"
        print(f"  [{i:2d}/{len(symbols)}] {flag} {sym:9s} rows={manifest[sym]['rows']:5d} "
              f"{manifest[sym]['start']}->{manifest[sym]['end']}")
        if not (RAW / f"{sym}.parquet").exists():
            time.sleep(pause)
    (PROCESSED / "manifest.json").write_text(json.dumps(manifest, indent=2))
    return manifest


def build_adjclose_panel(manifest: dict | None = None, clean: bool = True) -> pd.DataFrame:
    """Wide panel of adjusted-close prices (columns = usable symbols).

    With clean=True, isolated bad-tick spikes (beyond the QSE daily price limit that
    immediately revert) are removed so they don't create spurious explosive signals.
    """
    if manifest is None:
        manifest = json.loads((PROCESSED / "manifest.json").read_text())
    cols = {}
    for sym, meta in manifest.items():
        if not meta.get("usable"):
            continue
        path = RAW / f"{sym}.parquet"
        if path.exists():
            cols[sym] = pd.read_parquet(path)["adjclose"]
    panel = pd.DataFrame(cols).sort_index()
    if clean:
        from prediction.data.clean import clean_panel

        panel = clean_panel(panel)
        print(f"  [clean] removed {panel.attrs.get('spikes_fixed', 0)} bad-tick spikes")
    panel.to_parquet(PROCESSED / "adjclose_panel.parquet")
    return panel


def load_panel() -> pd.DataFrame:
    return pd.read_parquet(PROCESSED / "adjclose_panel.parquet")


def load_manifest() -> dict:
    return json.loads((PROCESSED / "manifest.json").read_text())
