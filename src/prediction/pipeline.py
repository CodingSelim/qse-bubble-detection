"""End-to-end QSE bubble-detection pipeline.

Steps: ensure data -> build market & sector indices -> run PSY/GSADF on the index,
every sector, and every constituent -> classify episodes -> save a summary table,
an episodes catalogue, and evidence charts.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

import pandas as pd

from prediction.analysis import analyze_series, summary_frame
from prediction.config import RESULTS
from prediction.data.load import build_adjclose_panel, download_universe, load_manifest
from prediction.data.universe import name_of, sector_of
from prediction.indices import market_index, sector_indices
from prediction.plotting import plot_psy


def ensure_data(force: bool = False) -> pd.DataFrame:
    try:
        man = load_manifest()
        if force:
            raise FileNotFoundError
    except (FileNotFoundError, KeyError):
        man = download_universe(force=force)
    return build_adjclose_panel(man)


def run(n_boot: int = 499, make_charts: bool = True, chart_top: int = 12) -> dict:
    panel = ensure_data()
    targets: list[tuple[str, pd.Series]] = []

    # Market index (equal-weight breadth proxy)
    targets.append(("QSE Equal-Weight Index", market_index(panel)))
    # Sector indices
    for sec, series in sorted(sector_indices(panel).items()):
        targets.append((f"SECTOR: {sec}", series))
    # Individual constituents
    for col in panel.columns:
        targets.append((f"{col} {name_of(col)}", panel[col]))

    records = []
    for label, series in targets:
        rec = analyze_series(label, series, n_boot=n_boot)
        if rec is not None:
            records.append(rec)

    summary = summary_frame(records)
    summary.to_csv(RESULTS / "psy_summary.csv", index=False)

    catalogue = {
        r["name"]: {
            "sector": sector_of(r["name"].split()[0]) if not r["name"].startswith(("QSE", "SECTOR"))
            else r["name"].replace("SECTOR: ", ""),
            "gsadf": r["gsadf"], "cv95": r["cv95"], "significant_95": r["significant_95"],
            "in_episode_now": r["in_episode_now"], "current_type": r["current_type"],
            "episodes": r["episodes"],
        }
        for r in records
    }
    (RESULTS / "episodes.json").write_text(json.dumps(catalogue, indent=2))

    meta = {
        "generated": datetime.now(timezone.utc).isoformat(),
        "n_series": len(records),
        "n_significant_95": int(summary["significant_95"].sum()),
        "data_end": str(panel.index.max().date()),
        "n_boot": n_boot,
    }
    (RESULTS / "run_meta.json").write_text(json.dumps(meta, indent=2))

    if make_charts:
        ranked = sorted(records, key=lambda r: r["gsadf"], reverse=True)
        charted = []
        # always chart the market index + top movers
        wanted = [r for r in records if r["name"].startswith("QSE")] + ranked[:chart_top]
        seen = set()
        for r in wanted:
            if r["name"] in seen:
                continue
            seen.add(r["name"])
            try:
                f = plot_psy(r["name"], r["_price"], r["_result"], r["episodes"])
                charted.append(str(f))
            except Exception as e:  # plotting must never break the run
                print(f"  [warn] chart failed for {r['name']}: {e}")
        meta["charts"] = charted

    return {"summary": summary, "meta": meta, "records": records}


if __name__ == "__main__":
    out = run()
    print(out["summary"].to_string(index=False))
