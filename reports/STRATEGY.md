# The Rule That Rules the QSE — Synthesis

After bubble detection, edge discovery, intervention testing, and intraday analysis, two findings
survive every honesty check and together explain *how the Qatar Stock Exchange actually works*.
Everything below is from **public data**, out-of-sample validated, with costs and artifacts
controlled. Research, not investment advice.

## Finding 1 — STRUCTURE: the QSE is an intraday market (returns accrue 09:30→13:15)

Decomposing every day into overnight (prev-close→open) and intraday (open→close), 2010–2026:

| Leg | Ann. return | Sharpe | t-stat (full / OOS) |
|---|---|---|---|
| **Intraday (open→close)** | **+36%** | **3.26** | 13.2 / 4.0 |
| Overnight (close→open) | **−6%** | 0.22 | 0.9 / −2.3 |

This is the **opposite** of the US/global "overnight anomaly," and it survives in the 12 most-liquid
blue chips (intraday Sharpe 2.18 gross, OOS t=2.3) — so it is **not** just small-cap bid-ask bounce.
Dividend ex-days were removed so they can't fake the overnight leg.

**Who can trade it:** survives only at ≤~5 bps/day round-trip → a **market-maker / prop** edge, not a
retail day-trade (retail QSE costs ~20–30 bps kill it). For everyone else it is an **execution rule**:
the overnight session is a structural loser — **enter near the open, never hold pure overnight
exposure.**

## Finding 2 — ALPHA: short-term weekly reversal (the tradeable rule)

Buy the past week's biggest losers, equal-weight, rebalance weekly. The only signal in a 13-strategy
battery that is significant (t>2) **both** in-sample (≤2019) and out-of-sample (≥2020):

| | In-sample | Out-of-sample |
|---|---|---|
| Sharpe | 0.95 | **0.93** |
| CAGR | 17.4% | **18.4%** |
| t-stat | 2.96 | 2.34 |

Net of 15 bps. Equity curve compounds ~15× vs the market's ~3.5× and keeps working post-2020.
**Lives in less-liquid names** (vanishes in the top-20 liquid set) → a **small-capital, low-cost,
capacity-constrained** edge that big money cannot arbitrage away. That is *why it persists*.

## The unified rule

> **The QSE systematically overreacts and mean-reverts, and its gains accrue intraday.**
> Buy oversold names (weekly losers), **execute at the open** to ride the intraday drift and skip the
> dead/negative overnight leg, hold ~1 week, repeat. Keep size small (the alpha is in illiquid names),
> keep costs low (the edge dies above ~30–50 bps), and forward paper-trade before risking capital.

This is corroborated by the index-level daily return autocorrelation of **−0.385** (massive systematic
reversal) and by both legs of the decomposition pointing the same way.

## What is NOT here (honest negatives)

- **No detectable state/QIA intervention footprint** favoring state-linked names: the one suggestive
  signal (strong closes) vanished once size/liquidity was controlled (t 3.0→1.4); 2017 blockade and
  2020 COVID showed state names *lagging*. Any state support is broad/index-level, not fingerprinted
  in daily data.
- **No current bubble** (GSADF + valuations agree; the market is cheap).
- **Ramadan / day-of-week / momentum / low-vol**: not robust out-of-sample.
- **Order-book depth (Level 2)**: not public/free — QSE sells it. We used the public OHLCV tape; the
  intraday-accrual fact is the closest public proxy to the microstructure story.

## Reproduce

```
PYTHONPATH=src python -m prediction.discover      # edge battery (IS/OOS)
PYTHONPATH=src python -m prediction.robustness     # cost/liquidity stress
PYTHONPATH=src python -m prediction.overnight      # intraday vs overnight
PYTHONPATH=src python -m prediction.edge           # live basket + equity curve
PYTHONPATH=src python -m prediction.intervention   # state-footprint tests
```
