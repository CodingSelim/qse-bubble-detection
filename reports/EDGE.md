# A GOLD Edge in the Qatar Stock Exchange — Short-Term Reversal

**Question:** after bubble detection, is there something *exploitable* — a recurring weakness most
people don't notice? **Answer:** yes, one signal survived strict out-of-sample validation: a
**short-term (weekly) reversal** effect. Buy the past week's biggest losers, equal-weight, rebalance
weekly. Honest caveats below — it is capacity-constrained, not a free lunch.

## How it was tested (anti-self-deception)

- Discovery in-sample **2010–2019**, validation out-of-sample **2020–2026** (never used to choose
  the signal).
- Decisions use only past data; returns applied to the *next* week; transaction costs on turnover.
- A whole **battery** was tested and **all results reported** (no cherry-picking): 12-1 & 6-1
  momentum, 1-month & 1-week reversal, low-volatility, MAX/lottery, Ramadan, turn-of-month,
  day-of-week.

## What survived — and what didn't

| Strategy | Sharpe IS | Sharpe OOS | t (OOS) | Verdict |
|---|---|---|---|---|
| **Weekly reversal (long-only, 15bps)** | **0.95** | **0.93** | **2.34** | **EDGE — holds OOS** |
| Weekly reversal, decile, 30bps | 0.81 | **1.18** | **2.97** | EDGE (concentrated) |
| 1-month reversal (long-only) | 0.85 | 0.67 | 1.69 | weak |
| 12-1 momentum (long-only) | 0.85 | 0.57 | 1.43 | fragile OOS |
| Low-vol / MAX (long-only) | ~0.5 | ~0.6–0.8 | <2 | weak |
| **Ramadan effect** | — | — | ~0 | **DEBUNKED (not significant)** |
| Day-of-week | flips sign IS→OOS | — | — | noise, not edge |

The weekly reversal is the **only** signal strong *and* significant (t>2) in **both** halves
independently. Equity curve: `reports/edge_reversal_equity.png` — it keeps compounding
out-of-sample while the market goes flat (~15× vs ~3.5× over 2010–2026 net of 15bps).

## The honest mechanism — why it persists ("the weakness not everyone notices")

The QSE is a **retail-driven frontier market**. Stocks **overreact** to weekly news/flows, then
**mean-revert**. The edge is strongest in **illiquid small-caps** — restricting to the 20 most
liquid names *erases* it (OOS t = 1.04). So the alpha lives precisely where **large institutions
cannot trade** without moving the price. That capacity constraint is *why* it has not been
arbitraged away — and why a nimble, small-capital, low-cost trader can plausibly harvest it while
big money can't.

## Stress tests (where it breaks)

| Cost (round-trip) | OOS Sharpe |
|---|---|
| 0 bps | 1.24 |
| 15 bps | 0.93 |
| 30 bps | 0.63 |
| 50 bps | 0.22 |
| 75 bps | −0.29 |

- **Cost-sensitive:** healthy ≤~20bps, marginal at 30bps, gone by 50bps. Execution quality is
  decisive.
- **Liquidity-constrained:** lives in small-caps; capacity is limited; slippage is the real enemy.
- **Drawdowns are real:** OOS max drawdown ≈ −35%. This is a risky, concentrated long book.
- **Multiple-testing:** ~13 strategies tested; the survivor is strong in both halves, but treat
  t-stats as screening, not proof. Forward paper-trading is the honest next gate.

## The live signal (reproducible 'prediction')

As of the latest data the rule would buy the recent losers (see
`data/results/current_reversal_portfolio.csv`), e.g. Industries Qatar, Medicare, Doha Insurance,
Mesaieed — names down most over the prior week, expected to bounce. Re-run weekly.

## Bottom line

A **genuine, recurring, out-of-sample-validated edge** exists in the QSE: **weekly short-term
reversal in less-liquid names**, capturable at small scale and low cost (Sharpe ~0.9 at 15bps),
fragile to high costs and not scalable to large capital. That is the realistic shape of a "gold
edge" in a frontier market — and it is the opposite of insider information: it is hiding in plain
sight in the public price data, persisting only because it is too small for the big players to bother.

> Research, not advice. Past performance ≠ future results. Forward paper-trade before risking capital.
