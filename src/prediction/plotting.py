"""Evidence charts: log price with BSADF detector and shaded bubble/crisis periods."""
from __future__ import annotations

import re

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from prediction.config import REPORTS
from prediction.methods.psy import PSYResult


def plot_psy(name: str, price: pd.Series, res: PSYResult, episodes: list[dict], outfile=None):
    """Two-panel figure: (top) price with shaded episodes, (bottom) BSADF vs 95% CV."""
    s = price.dropna()
    idx = s.index
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 7), sharex=True, height_ratios=[2, 1])

    ax1.plot(idx, s.values, color="#1f3b73", lw=1.1)
    ax1.set_yscale("log")
    ax1.set_ylabel("price (log, QAR)")
    ax1.set_title(f"{name} — PSY/GSADF bubble detection  (GSADF={res.gsadf:.2f}, 95% CV={res.gsadf_cv[0.95]:.2f})")

    for e in episodes:
        a = pd.Timestamp(e["start"])
        b = pd.Timestamp(e["end"])
        color = "#d62728" if e["type"] == "bubble" else "#7f7f7f"
        ax1.axvspan(a, b, color=color, alpha=0.18)
        ax2.axvspan(a, b, color=color, alpha=0.18)

    bsadf = res.bsadf.copy()
    cv = res.bsadf_cv.copy()
    ax2.plot(idx, bsadf, color="#1f3b73", lw=0.9, label="BSADF")
    ax2.plot(idx, cv, color="#d62728", lw=0.9, ls="--", label="95% critical")
    ax2.set_ylabel("BSADF")
    ax2.legend(loc="upper left", fontsize=8)
    ax2.xaxis.set_major_locator(mdates.YearLocator(2))
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))

    # legend for shading
    from matplotlib.patches import Patch

    ax1.legend(
        handles=[Patch(color="#d62728", alpha=0.3, label="bubble"),
                 Patch(color="#7f7f7f", alpha=0.3, label="crisis/crash")],
        loc="upper left", fontsize=8,
    )

    fig.tight_layout()
    if outfile is None:
        safe = re.sub(r"[^0-9A-Za-z]+", "_", name).strip("_")
        outfile = REPORTS / f"psy_{safe}.png"
    fig.savefig(outfile, dpi=120)
    plt.close(fig)
    return outfile
