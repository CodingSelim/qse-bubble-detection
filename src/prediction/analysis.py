"""Analysis layer: run PSY on price series, extract and classify episodes.

The PSY/BSADF detector flags *explosive* behaviour in either direction. Following
Phillips & Shi (2018, "Real-time monitoring of asset markets: bubbles and crises"),
we classify each date-stamped episode by the sign of its cumulative return:
positive => speculative BUBBLE, negative => CRISIS / crash. This separates true
exuberance from the collapse the same statistic also detects.
"""
from __future__ import annotations

from dataclasses import asdict

import numpy as np
import pandas as pd

from prediction.methods.psy import PSYResult, run_psy


def extract_episodes(index: pd.DatetimeIndex, log_price: np.ndarray, flags: np.ndarray) -> list[dict]:
    """Turn a boolean flag array into classified episodes with dates and returns."""
    episodes = []
    i, n = 0, len(flags)
    while i < n:
        if flags[i]:
            j = i
            while j < n and flags[j]:
                j += 1
            start, end = i, j - 1
            ret = float(np.exp(log_price[end] - log_price[start]) - 1.0)
            episodes.append(
                {
                    "start": index[start].date().isoformat(),
                    "end": index[end].date().isoformat(),
                    "days": int(end - start + 1),
                    "return_pct": round(ret * 100, 1),
                    "type": "bubble" if ret > 0 else "crisis",
                }
            )
            i = j
        else:
            i += 1
    return episodes


def analyze_series(
    name: str,
    price: pd.Series,
    n_boot: int = 499,
    seed: int = 42,
    cv_method: str = "mc",
    min_obs: int = 250,
) -> dict | None:
    """Run PSY on a single price series and summarise. Returns None if too short."""
    s = price.dropna()
    if len(s) < min_obs:
        return None
    logp = np.log(s.values)
    res: PSYResult = run_psy(logp, n_boot=n_boot, seed=seed, cv_method=cv_method)
    episodes = extract_episodes(s.index, logp, res.is_bubble)
    bubbles = [e for e in episodes if e["type"] == "bubble"]
    crises = [e for e in episodes if e["type"] == "crisis"]

    # currently in an explosive state? (last observation flagged)
    in_episode_now = bool(res.is_bubble[-1])
    current_type = None
    if in_episode_now and episodes:
        current_type = episodes[-1]["type"]

    return {
        "name": name,
        "n": res.n,
        "start": s.index.min().date().isoformat(),
        "end": s.index.max().date().isoformat(),
        "gsadf": round(res.gsadf, 3),
        "sadf": round(res.sadf, 3),
        "cv95": round(res.gsadf_cv[0.95], 3),
        "cv99": round(res.gsadf_cv[0.99], 3),
        "significant_95": bool(res.gsadf > res.gsadf_cv[0.95]),
        "significant_99": bool(res.gsadf > res.gsadf_cv[0.99]),
        "n_bubbles": len(bubbles),
        "n_crises": len(crises),
        "bubble_days": int(sum(e["days"] for e in bubbles)),
        "in_episode_now": in_episode_now,
        "current_type": current_type,
        "max_bubble": max(bubbles, key=lambda e: e["return_pct"], default=None),
        "last_bubble": bubbles[-1] if bubbles else None,
        "episodes": episodes,
        # keep arrays out of the summary row; available via _result for plotting
        "_result": res,
        "_price": s,
    }


def summary_frame(records: list[dict]) -> pd.DataFrame:
    """Tidy summary table (drops heavy internal fields)."""
    drop = {"episodes", "_result", "_price", "max_bubble", "last_bubble"}
    rows = [{k: v for k, v in r.items() if k not in drop} for r in records if r]
    df = pd.DataFrame(rows)
    return df.sort_values("gsadf", ascending=False).reset_index(drop=True)
