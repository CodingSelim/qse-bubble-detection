# Qatar Stock Exchange — Bubble Detection & Anomalies

An integrated, fully reproducible econometric study of the Qatar Stock Exchange (QSE): a 49-constituent
daily panel (2010–2026) tested for speculative **price bubbles** with valuation and factor cross-checks.
Built from public data only — no material non-public information.

## 📄 Paper

**[Read the paper (PDF) →](paper/qse_paper.pdf)** &nbsp;·&nbsp; [LaTeX source](paper/qse_paper.tex)

*Bubbles, Microstructure, and Harvestable Anomalies in the Qatar Stock Exchange: An Integrated
Econometric Framework* — Selim Akl, June 2026.

> GitHub renders the PDF in its built-in viewer when you open the link above.

## The core test

Bubbles are detected with the Phillips–Shi–Yu **GSADF** explosive-root test. For each window the ADF
regression is

$$\Delta y_t = \alpha_{r_1,r_2} + \beta_{r_1,r_2}\, y_{t-1} + \sum_{i=1}^{k} \psi_i\, \Delta y_{t-i} + \varepsilon_t,$$

and the statistic sups the ADF $t$-ratio over all start/end fractions:

$$\mathrm{GSADF}(r_0) = \sup_{\substack{r_2 \in [r_0,\,1] \\ r_1 \in [0,\,r_2 - r_0]}} \mathrm{ADF}_{r_1}^{r_2}.$$

A bubble is date-stamped where the backward statistic exceeds its critical value, $\mathrm{BSADF}_t > cv_t^{\beta}$.

## What I did

- **Built** a reproducible 49-stock QSE daily panel (2010–2026) from public Yahoo prices + fundamentals.
- **Implemented** the PSY SADF/GSADF engine natively (closed-form prefix-sum ADF + numba), then
  **validated** it (no false positive on random walks, detects simulated explosives) and **calibrated**
  it against the published PSY critical-value tables.
- **Date-stamped** historical episodes and classified each as a *bubble* (rising) or *crisis* (falling).
- **Cross-checked** with cross-sectional valuation (P/E, P/B, dividend yield) fused into a bubble-risk score.
- **Decomposed** returns into overnight vs. intraday components.
- **Ran** Fama–MacBeth factor regressions and turned them into a deployable factor portfolio.

## Finding (data → 2026-06-09)

**No active, market-wide bubble.** GSADF shows no explosive state at the index level at the sample end,
and valuations are cheap-to-fair (cap-weighted P/E ≈ 15.7, P/B ≈ 1.44, dividend yield ≈ 5.1%). The
dominant historical episode was the 2013–2014 rally; real estate is the most bubble-prone sector.

## Quick start

```bash
python -m venv .venv && .venv/Scripts/activate     # Windows
pip install -r requirements.txt
PYTHONPATH=src python -m prediction.pipeline        # full run
PYTHONPATH=src python -m pytest                     # validate + calibrate the engine
```

Outputs land in `data/results/` (CSV/JSON) and `reports/` (charts, findings).

## Layout

```
src/prediction/   data acquisition, PSY/LPPLS methods, indices, analysis, bubble score, pipeline
paper/            LaTeX paper (PDF + source), cited methods brief, source papers
reports/          FINDINGS.md, ECONOMETRIC.md, EDGE.md + charts
tests/            engine validation (no false positive / detects bubble / calibrated CVs)
```

Primary reference: Phillips, Shi & Yu (2015), *International Economic Review* 56(4).
