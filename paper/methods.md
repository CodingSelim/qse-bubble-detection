# Methods Brief — QSE Bubble Detection

*Compiled from a verified multi-source deep-research sweep (22/25 claims confirmed 3-0 against
primary sources: PSY 2015 IER, Hu 2023 J. Econ. Surveys, exuber JSS/Dallas Fed WP, lppls PyPI).*

## Primary method: GSADF / PSY explosive-root test

**Citation.** Phillips, Shi & Yu (2015), "Testing for Multiple Bubbles: Historical Episodes of
Exuberance and Collapse in the S&P 500", *International Economic Review* 56(4):1043–1077; and the
companion limit-theory paper (IER 56(4)). Builds on Phillips, Wu & Yu (2011) SADF.

**Why.** Standard full-sample ADF has almost no power when explosive episodes are punctuated by
collapses (Evans 1991). GSADF uses a double-recursive flexible window (varying both window start
τ₁ and end τ₂), takes the supremum of right-tailed ADF statistics, and **date-stamps** the
origination and collapse of *multiple* bubbles. Adopted by the Federal Reserve Bank of Dallas to
monitor international housing markets — i.e. the canonical "housing-bubble" detector.

**Definitions.**
- ADF regression (right-tailed, lag 0): Δyₜ = α + β yₜ₋₁ + εₜ; test stat = β̂/se(β̂), reject unit
  root in favour of *explosive* when stat exceeds a right-tailed critical value.
- `SADF` = sup over τ₂ of ADF on [0, τ₂]  (fix τ₁=0).
- `BSADF(τ₂)` = sup over τ₁∈[0, τ₂−r₀] of ADF on [τ₁, τ₂]  (backward sup ADF).
- `GSADF` = sup over τ₂ of BSADF(τ₂).
- Date-stamp: bubble originates at first τ₂ where BSADF(τ₂) crosses **above** the critical-value
  sequence, terminates at first subsequent crossing **below**; enforce a minimum duration
  (≈ log(T) observations) to suppress transient false positives.

**Confirmed parameters.**
- Minimum window `r₀ = 0.01 + 1.8/√T`  (T = sample length).
- ADF lag fixed at **0** (or 1). IC-based lag selection → severe size distortion.
- Critical values from **bootstrap** (2000 reps in Hu 2023). Use a **wild bootstrap** on first
  differences (Rademacher weights) for robustness to time-varying volatility / heteroskedasticity
  (psymonitor composite-bootstrap rationale) — important for GCC volatility around the 2017
  blockade and commodity/LNG cycles.

**Reference implementations.** R: `exuber` (`radf`/`datestamp`, JSS v103i10), `psymonitor`
(Phillips & Shi 2020, GitHub itamarcaspi/psymonitor — *not* reliably on CRAN). No mature Python
package → we implement natively (prefix-sum closed-form ADF + numba), validated against simulated
explosive and random-walk series.

**Known limitations (affect interpretation, not validity).** Size distortion under TGARCH/
time-varying volatility (mitigated by wild bootstrap); sensitivity to data frequency and sample
end date ("current bubble" is vintage-dependent); possible false positives in real-time BSADF
dating (mitigated by min-duration rule).

## Complementary method: LPPLS crash model

**Citation.** Sornette, *Why Stock Markets Crash* (Princeton UP, 2002); Filimonov & Sornette
(2013, Physica A) stable calibration; Demos & Sornette (2017, arXiv:1707.07162) Lagrange
regularisation. Package: Python `lppls`.

**Form.** E[ln p(t)] = A + B(t_c−t)^m + C(t_c−t)^m·cos(ω·ln(t_c−t) − φ). A bubble = faster-than-
exponential growth with log-periodic oscillations accelerating toward a critical time t_c.

## Cross-checks we build ourselves (research gap — novel for QSE)

- **Valuation ratios**: price-to-fundamental signals from public data (P/B, dividend yield,
  trailing P/E; CAPE-style where earnings history allows). Elevated + explosive = stronger signal.
- **ML / regime methods**: Markov-switching / structural-break dating, and unsupervised anomaly
  detection (Isolation Forest, change-point) on returns/valuation features as an independent
  corroboration layer.

## Open empirical gap (our contribution)

No published study was found applying GSADF/LPPLS specifically to the Qatar Exchange (QE All Share
/ QE constituents) and treating Qatar-specific shocks (2017 blockade, LNG cycle, 2022 World Cup).
This project fills that gap.
