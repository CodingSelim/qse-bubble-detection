# Making Money with Econometrics — A Capacity-Friendly QSE Factor Strategy

For *good money* (large, long-horizon capital) the edge isn't micro-timing — it's a disciplined,
econometrically-validated **multi-factor portfolio in liquid large-caps**. Built point-in-time,
validated out-of-sample, costs included. Research, not advice.

## Step 1 — Which characteristics actually predict QSE returns? (Fama–MacBeth)

Monthly cross-sectional regressions of forward return on z-scored characteristics, 167 months:

| Factor | Avg coef (bps/mo) | FM t-stat | Verdict |
|---|---|---|---|
| Market drift (alpha) | +76.8 | 2.28 | market rises over time |
| **Momentum (12-1)** | **+28.4** | **1.97** | **the real cross-sectional predictor** |
| Income (div yield) | +13.7 | 0.52 | positive, not significant monthly |
| Short-term reversal | +13.1 | 0.80 | positive, not significant monthly |
| Low-volatility | −1.6 | −0.11 | **does not work in QSE** |

Econometric takeaway: **momentum** is the dominant return predictor; income contributes cash flow
(the ~5% yield) even though its *cross-sectional* signal is weak; low-vol is a dead factor here.

## Step 2 — The portfolio (deployable by real capital)

Composite z-score of {income, low-vol, momentum, reversal}, **top tercile of the 20 most-liquid
names**, **quarterly** rebalance, **20 bps** costs, long-only.

| | Strategy | QSE market |
|---|---|---|
| CAGR (full) | **12.2%** | 6.5% |
| Sharpe (full) | **0.79** | 0.47 |
| Sharpe (out-of-sample ≥2020) | **1.49** | — |
| Max drawdown | −28% | −31% |
| CAPM alpha vs market | **~13%/yr, t≈2.8–3.0** | — |

Robust across weightings (FM-aligned/income-tilted/balanced all give CAGR 11–12.4%, alpha t≈2.7–3.0).
Equity curve: `reports/factor_portfolio_equity.png` — clean out-of-sample divergence, ~4.5× vs ~1.9×.

**Honest caveat:** beta ≈ 0 vs the equal-weight index means part of the "alpha" is a *large-cap
segment* difference, not pure skill; and quarterly CAPM rests on ~67 points (small sample). The
return/risk improvement and OOS persistence are real; don't read the 13% as guaranteed skill alpha.

## Step 3 — Current model portfolio (live)

Top-tercile liquid names by the factor score today (`data/results/model_portfolio.csv`):

| Ticker | Name | Sector | Thesis overlap |
|---|---|---|---|
| QFLS | Qatar Fuel (Woqod) | Consumer/Energy | domestic + income |
| IQCD | Industries Qatar | Industrials | **North Field LNG/petrochem** |
| QAMC | Qamco (Aluminium) | Basic Materials | energy-linked |
| QIIK | Qatar Intl Islamic Bank | Banks | **foreign-flow re-rating** |
| MARK | Masraf Al Rayan | Banks | **foreign-flow re-rating** |
| CBQK | Commercial Bank | Banks | deep value + income |

The factor model and the macro thesis (`reports/LONGTERM.md`) **independently select the same names** —
LNG beneficiaries + banks positioned for the May-2026 foreign-ownership opening.

## How to actually run "good money" here

1. **Core (70–80%)**: this liquid factor basket, equal-weight, quarterly rebalance, reinvest the ~5%
   dividends. Tilt momentum (the validated factor) and income (the cash flow).
2. **Macro overlay**: overweight the LNG complex (IQCD, QGTS, MPHC, QEWS) and QNB (foreign-flow).
3. **Discipline**: keep costs ≤20 bps, scale in, hold for years; expect **low-to-mid-teens** total
   return if catalysts play out, ~5% income floor — not a 10×.
4. **Risk**: single-country, oil/LNG cycle, geopolitics, concentration. Size accordingly; this is
   research, not personalised advice — use a licensed advisor.

## Reproduce
```
PYTHONPATH=src python -m prediction.factors     # Fama-MacBeth + backtest
```
