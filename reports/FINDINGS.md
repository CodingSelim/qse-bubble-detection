# Is There a Bubble in the Qatar Stock Exchange? — Findings

**Data through 2026-06-09 · 49 QSE constituents · daily 2010–2026 · methods validated and
calibrated against published benchmarks.** This is an interim evidence report (the prototype),
not the final paper.

## Headline

**No active, market-wide speculative bubble is detected in the Qatar Stock Exchange as of
June 2026.** Two independent methods agree:

1. **Price dynamics (PSY/GSADF explosive-root test).** The QSE equal-weight index is *not* in an
   explosive state at the sample end. Its last explosive episode dates to the 2013–2014 rally;
   recent (2025–2026) flags are localized and several are *crashes*, not bubbles.
2. **Valuation levels.** The market is cheaply-to-fairly valued: cap-weighted **P/E ≈ 15.7**,
   **P/B ≈ 1.44**, **dividend yield ≈ 5.1%**. Bubbles show the opposite (high P/E, high P/B,
   compressed yield). A 5% dividend yield is characteristic of a *cheap* market.

A bubble requires both explosive dynamics *and* stretched valuation. The QSE currently shows
neither at the index level. The honest finding is the value here — the same discipline that found
the US housing bubble also tells you when there isn't one.

## What the method found (and how we trust it)

The engine is the **Phillips–Shi–Yu GSADF test** (2015, *Int. Economic Review*) — the recursive
right-tailed unit-root test the Federal Reserve Bank of Dallas uses to monitor housing bubbles.
Before using it on QSE data we validated it:

- **No false positive** on a pure random walk; **detects** an embedded explosive bubble; correctly
  **date-stamps** origination and clears after a collapse (unit tests).
- **Calibrated**: our Monte-Carlo GSADF 95% critical values reproduce the published PSY tables
  (T=200 → 2.07 vs PSY ~2.07).
- Episodes are **classified by direction** (Phillips & Shi 2018): rising = bubble, falling =
  crisis/crash — because the same statistic detects both.

## Where exuberance *has* concentrated

| Rank | Series | GSADF | 95% CV | Read |
|---|---|---|---|---|
| 1 | **Ezdan Holding (Real Estate)** | 10.63 | 2.50 | Extreme historical bubble (2014, 2020); now deflating |
| — | **Real Estate sector** | 6.66 | 2.51 | **Most explosive sector** — mirrors the US housing parallel |
| 2 | Mazaya Qatar (Real Estate) | 6.27 | 2.41 | Multiple episodes |
| 3 | Masraf Al Rayan (Bank) | 6.09 | 2.42 | |
| — | **QSE Equal-Weight Index** | 5.15 | 2.54 | Significant historically; **not active now** |

**47 of 60 series** (index + sectors + stocks) show statistically significant explosive episodes
*somewhere* in 2010–2026 — exuberance is recurrent, but episodic and followed by corrections.

The dominant index-level episode is the **2013–2014 Qatar/GCC rally** ahead of the 2014 MSCI
Emerging-Market upgrade, which corrected with the 2015–2016 oil-price crash — a real, documented
bubble the test recovers cleanly (see `reports/psy_QSE.png`).

## Combined bubble-risk screen (dynamics × valuation)

Fusing GSADF exceedance with current valuation (P/E, P/B, yield) into a 0–100 score, the
cross-section averages **40.6/100** with a maximum of **78** — elevated pockets, no extreme. Top
watch-names: Dlala Brokerage (78), Vodafone Qatar (75), Lesha Bank (73), Ezdan (71). None is in an
active explosive episode. Full table: `data/results/bubble_scores.csv`.

## The 2025 mini-wave (now deflated)

A cluster of *stock-level* bubble episodes appeared in mid-2025 — Vodafone Qatar (+10%, 44d),
Doha Bank (+14%, 34d), Lesha Bank (+18%, 24d), Medicare/Healthcare (+24%, 33d). These have since
terminated; no successor episode is active at the sample end. Worth monitoring, not alarming.

## Caveats (honest limitations)

- **Real-time edge is noisy.** Detection at the very last observations is inherently weak (small
  window); "no active bubble" is robust but the final weeks carry uncertainty.
- **Equal-weight index** (no official weights) over-weights small, volatile names. Isolated
  bad-tick spikes are removed (50 cleaned: beyond the QSE ±10% daily limit and immediately
  reverting); the conclusion is unchanged after cleaning.
- **Valuations are current snapshots** from Yahoo; a historical CAPE-style series would strengthen
  the level analysis and is the next data target.
- **"Current" is vintage-dependent** — this is a live monitor; re-running on fresh data is built in.

## Reproduce

```
PYTHONPATH=src python -m prediction.pipeline      # full run -> data/results/ + reports/
PYTHONPATH=src python -m pytest                    # validate the engine
```

Artifacts: `data/results/psy_summary.csv`, `data/results/episodes.json`,
`data/processed/fundamentals.parquet`, `reports/psy_*.png`.
