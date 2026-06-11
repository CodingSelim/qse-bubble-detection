# QSE for Strong Capital, Long Horizon — What's Actually Promising

The microstructure edges (reversal, intraday) are **useless for big money** — they live in illiquid
names and die when you deploy size. For strong capital over years, the real thesis rests on
valuation, income, structural growth, and a concrete 2026 catalyst. Research, not advice.

## The setup: cheap, high-income, USD-pegged

- Cap-weighted **P/E ≈ 15.7**, **earnings yield 6.4%**, **dividend yield ≈ 5.1%**, **P/B ≈ 1.4**.
- Baseline long-run expected return ≈ **dividend yield + real earnings growth ≈ 7–10%/yr** — and the
  **QAR is pegged to USD at 3.64**, so for a dollar investor this is largely a hard-currency return
  with a ~5% income floor while you wait.
- No current bubble (GSADF + valuations agree). You are buying a *cheap* market, not an expensive one.

## Three legs of the thesis

**1. Structural growth — North Field LNG.** QatarEnergy is lifting LNG capacity **77 → 142 MTPA by
2030 (+84%)**, $29B capex; Train 1 first LNG Nov 2025, Trains 2–4 ramping 2026–27. Direct listed
beneficiaries: **Industries Qatar (IQCD)**, **Nakilat (QGTS — owns the LNG tanker fleet)**,
**Mesaieed Petrochemical (MPHC)**, **Qatar Electricity & Water (QEWS)**, **Gulf International
Services (GISS)**.

**2. The 2026 catalyst — foreign ownership opened to 49%.** On **27 May 2026** Qatar raised the
foreign-ownership limit on listed stocks to **49%** (from effectively ~25% of free float / often ~5%
of capital), and removed the per-company approval friction. This is a structural **re-rating
catalyst**: it unlocks foreign inflows and likely higher MSCI/index weights, with the biggest pull on
names that were previously foreign-capped — above all **QNB**. "Qatar draws record wave of foreign
investors."

**3. Quality income at a discount.** The screen (`data/results/longterm_screen.csv`) finds liquid
large-caps trading below book with 5–8% yields:

| Name | Sector | P/E | P/B | Div yield | ROE | Note |
|---|---|---|---|---|---|---|
| **QNB** | Banks | 9.8 | 1.5 | 4.3% | 14.6% | Biggest foreign-flow beneficiary; core holding |
| **Industries Qatar** | Industrials | 17 | 1.9 | 6.8% | — | Direct LNG/petrochem |
| **Commercial Bank** | Banks | 9.1 | 0.65 | 7.3% | 7.9% | Deep value + income |
| **Qatar Elec & Water** | Utilities | 11.6 | 1.0 | 5.3% | 9.0% | Stable infrastructure |
| **Nakilat (QGTS)** | Energy | — | — | — | — | Ships the LNG; volume grows with North Field |
| **Barwa RE** | Real Estate | 7.5 | 0.41 | 7.7% | 5.6% | Cheapest; more cyclical |

## A coherent big-capital structure

A concentrated **quality-value-income core** of liquid large-caps sitting at the intersection of the
two catalysts: **QNB** (foreign-flow re-rating) + the **LNG complex** (IQCD, QGTS, QEWS, MPHC) +
**deep-value income** (Commercial Bank), collecting ~5–6% dividends (USD-pegged) while the re-rating
and LNG earnings compound. Reinvest dividends. Scale in; don't chase.

## Honest expectations and risks

- **"Big gains" realistically = low-to-mid-teens total return** *if* the catalysts play out (cheap
  re-rating + foreign inflows + LNG growth), on a ~5% income floor. This is a stable, cheap,
  dividend market — **not** a 10×. Anyone promising explosive gains here is selling something.
- **Risks:** oil/LNG price cycle; **geopolitics** (a 2025–26 Iran-conflict episode paused North Field
  construction); index concentration (QNB + IQCD dominate the market cap); liquidity/repatriation
  even at 49%; single-country exposure.
- **Validation:** the QIA itself ($600B SWF) tilts to financials/infrastructure — the same direction
  as this thesis.
- This is **research, not personalised advice**. With strong capital, do independent due diligence and
  use a licensed advisor; consider the MSCI Qatar ETF (QAT) for a diversified, liquid wrapper.

## Reproduce
```
PYTHONPATH=src python -m prediction.longterm
```
