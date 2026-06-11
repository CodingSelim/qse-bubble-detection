"""Detect statistical footprints consistent with large state-linked support.

Every test compares a STATE-LINKED basket to a PRIVATE basket using only public
OHLCV data. Patterns are *consistent with* systematic institutional behaviour;
they are hypotheses, not proof of any specific action. The 2017 blockade — when
the QIA publicly stated it supported local markets — is used as a known anchor.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from prediction.config import RAW, RESULTS
from prediction.data.load import load_manifest
from prediction.state_linked import PRIVATE, STATE_LINKED


def _load_field(field: str) -> pd.DataFrame:
    man = load_manifest()
    cols = {}
    for sym, meta in man.items():
        if not meta.get("usable"):
            continue
        path = RAW / f"{sym}.parquet"
        if path.exists():
            cols[sym] = pd.read_parquet(path)[field]
    return pd.DataFrame(cols).sort_index()


def load_ohlc() -> dict[str, pd.DataFrame]:
    return {f: _load_field(f) for f in ["open", "high", "low", "close", "adjclose"]}


def _basket_ret(adj: pd.DataFrame, names) -> pd.Series:
    cols = [c for c in names if c in adj.columns]
    return adj[cols].pct_change().mean(axis=1)


def _ttest(a: pd.Series, b: pd.Series) -> float:
    a, b = a.dropna(), b.dropna()
    if len(a) < 10 or len(b) < 10:
        return np.nan
    s = np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    return float((a.mean() - b.mean()) / s) if s > 0 else np.nan


def quarter_end_effect(adj: pd.DataFrame) -> pd.DataFrame:
    """Mean return on the last N trading days of each quarter: state vs private."""
    rets = adj.pct_change()
    idx = rets.index
    q = pd.Series(idx, index=idx).dt.to_period("Q")
    last_days = pd.Series(idx, index=idx).groupby(q).transform("max")
    is_qend = (pd.Series(idx, index=idx) >= last_days - pd.Timedelta(days=4)) & \
              (pd.Series(idx, index=idx) <= last_days)
    rows = []
    for label, names in [("state", STATE_LINKED), ("private", PRIVATE)]:
        br = _basket_ret(adj, names)
        rows.append({
            "basket": label,
            "qend_mean_bps": round(br[is_qend.values].mean() * 1e4, 2),
            "other_mean_bps": round(br[~is_qend.values].mean() * 1e4, 2),
            "lift_bps": round((br[is_qend.values].mean() - br[~is_qend.values].mean()) * 1e4, 2),
        })
    df = pd.DataFrame(rows)
    # state-vs-private difference-in-differences on quarter-end days
    s = _basket_ret(adj, STATE_LINKED)
    p = _basket_ret(adj, PRIVATE)
    df.attrs["t_state_qend_vs_private_qend"] = round(_ttest(s[is_qend.values], p[is_qend.values]), 2)
    return df


def close_strength(ohlc: dict) -> pd.DataFrame:
    """Close Location Value (CLV) = (2*close-high-low)/(high-low) in [-1,1].
    High CLV = closing near the day's high (buying into the close)."""
    hi, lo, cl = ohlc["high"], ohlc["low"], ohlc["close"]
    rng = (hi - lo).replace(0, np.nan)
    clv = (2 * cl - hi - lo) / rng
    rows = []
    for label, names in [("state", STATE_LINKED), ("private", PRIVATE)]:
        cols = [c for c in names if c in clv.columns]
        b = clv[cols].mean(axis=1)
        rows.append({"basket": label, "mean_CLV": round(b.mean(), 4),
                     "pct_strong_close": round((b > 0.5).mean() * 100, 1)})
    df = pd.DataFrame(rows)
    sc = clv[[c for c in STATE_LINKED if c in clv.columns]].mean(axis=1)
    pc = clv[[c for c in PRIVATE if c in clv.columns]].mean(axis=1)
    df.attrs["t_state_vs_private_CLV"] = round(_ttest(sc, pc), 2)
    return df


def downside_defense(adj: pd.DataFrame, drop_thresh: float = -0.01) -> pd.DataFrame:
    """Next-day basket return following a market down day (a 'floor' footprint)."""
    mkt = adj.pct_change().mean(axis=1)
    down = mkt < drop_thresh
    nextday = {label: _basket_ret(adj, names).shift(-1) for label, names in
               [("state", STATE_LINKED), ("private", PRIVATE)]}
    rows = []
    for label, nd in nextday.items():
        rows.append({"basket": label,
                     "after_down_bps": round(nd[down.values].mean() * 1e4, 2),
                     "normal_bps": round(nd[~down.values].mean() * 1e4, 2),
                     "rebound_lift_bps": round((nd[down.values].mean() - nd[~down.values].mean()) * 1e4, 2)})
    df = pd.DataFrame(rows)
    df.attrs["t_state_vs_private_rebound"] = round(
        _ttest(nextday["state"][down.values], nextday["private"][down.values]), 2)
    return df


def event_study(adj: pd.DataFrame, event: str, pre: int = 20, post: int = 120) -> pd.DataFrame:
    """Cumulative basket return around an event date: state vs private."""
    rets = adj.pct_change()
    e = pd.Timestamp(event)
    window = rets.loc[e - pd.Timedelta(days=pre * 2): e + pd.Timedelta(days=post * 2)]
    out = {}
    for label, names in [("state", STATE_LINKED), ("private", PRIVATE)]:
        br = window[[c for c in names if c in window.columns]].mean(axis=1)
        rel = br.loc[e - pd.Timedelta(days=pre * 2):]
        out[label] = (1 + rel).cumprod() - 1
    df = pd.DataFrame(out)
    return df


def comovement(adj: pd.DataFrame, window: int = 60) -> pd.Series:
    """Rolling average pairwise correlation within the state basket (coordination)."""
    cols = [c for c in STATE_LINKED if c in adj.columns]
    r = adj[cols].pct_change()
    def avg_corr(x):
        c = np.corrcoef(x, rowvar=False)
        iu = np.triu_indices_from(c, k=1)
        return np.nanmean(c[iu])
    vals = r.rolling(window).apply(lambda s: np.nan, raw=False)  # placeholder dims
    # compute manually on a rolling basis
    out = pd.Series(index=r.index, dtype=float)
    arr = r.values
    for i in range(window, len(r)):
        block = arr[i - window:i]
        block = block[:, ~np.isnan(block).any(axis=0)]
        if block.shape[1] >= 3:
            c = np.corrcoef(block, rowvar=False)
            iu = np.triu_indices_from(c, k=1)
            out.iloc[i] = np.nanmean(c[iu])
    return out


def run_intervention() -> dict:
    ohlc = load_ohlc()
    adj = ohlc["adjclose"]
    qe = quarter_end_effect(adj)
    cs = close_strength(ohlc)
    dd = downside_defense(adj)
    blockade = event_study(adj, "2017-06-05")
    covid = event_study(adj, "2020-03-09")

    summary = {
        "quarter_end": qe.to_dict("records"),
        "quarter_end_t": qe.attrs.get("t_state_qend_vs_private_qend"),
        "close_strength": cs.to_dict("records"),
        "close_strength_t": cs.attrs.get("t_state_vs_private_CLV"),
        "downside_defense": dd.to_dict("records"),
        "downside_defense_t": dd.attrs.get("t_state_vs_private_rebound"),
        "blockade_2017_state_120d": round(float(blockade["state"].iloc[-1]) * 100, 1),
        "blockade_2017_private_120d": round(float(blockade["private"].iloc[-1]) * 100, 1),
        "covid_2020_state_120d": round(float(covid["state"].iloc[-1]) * 100, 1),
        "covid_2020_private_120d": round(float(covid["private"].iloc[-1]) * 100, 1),
    }
    import json
    (RESULTS / "intervention.json").write_text(json.dumps(summary, indent=2, default=str))
    return {"summary": summary, "qe": qe, "cs": cs, "dd": dd,
            "blockade": blockade, "covid": covid}


if __name__ == "__main__":
    out = run_intervention()
    pd.set_option("display.width", 200)
    print("=== Quarter-end effect (state vs private) ===")
    print(out["qe"].to_string(index=False), "\n t(state qend vs private qend):", out["qe"].attrs.get("t_state_qend_vs_private_qend"))
    print("\n=== Close strength / buying-into-close ===")
    print(out["cs"].to_string(index=False), "\n t(state vs private CLV):", out["cs"].attrs.get("t_state_vs_private_CLV"))
    print("\n=== Downside defense (next-day rebound after market drop) ===")
    print(out["dd"].to_string(index=False), "\n t(state vs private rebound):", out["dd"].attrs.get("t_state_vs_private_rebound"))
    s = out["summary"]
    print(f"\n=== 2017 blockade (QIA support, documented): 120d cum return ===")
    print(f"  state={s['blockade_2017_state_120d']}%  private={s['blockade_2017_private_120d']}%")
    print(f"=== 2020 COVID: 120d cum return ===")
    print(f"  state={s['covid_2020_state_120d']}%  private={s['covid_2020_private_120d']}%")
