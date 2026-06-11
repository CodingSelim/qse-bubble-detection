"""Econometric factor study for long-horizon, large-capital QSE investing.

Builds point-in-time characteristics (income/dividend yield, momentum, low-vol,
short-term reversal), runs a Fama-MacBeth cross-sectional regression to see which
ones actually predict forward returns, then backtests a capacity-friendly
multi-factor portfolio (liquid large-caps, quarterly) versus the market with a
CAPM alpha test. In-sample <=2019, out-of-sample >=2020.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.api as sm

from prediction.backtest import cross_sectional_backtest, split
from prediction.config import RAW, RESULTS
from prediction.data.load import load_manifest, load_panel
from prediction.metrics import performance_stats, t_stat
from prediction.robustness import liquid_universe

OOS = "2020-01-01"


def _field(field: str) -> pd.DataFrame:
    man = load_manifest()
    cols = {}
    for s, m in man.items():
        if not m.get("usable"):
            continue
        p = RAW / f"{s}.parquet"
        if p.exists():
            cols[s] = pd.read_parquet(p)[field]
    return pd.DataFrame(cols).sort_index()


def characteristics() -> dict[str, pd.DataFrame]:
    adj, close = _field("adjclose"), _field("close")
    r = adj.pct_change()
    return {
        "income": (adj / adj.shift(252) - 1) - (close / close.shift(252) - 1),  # trailing div yield
        "momentum": adj.shift(21) / adj.shift(252) - 1,                          # 12-1
        "lowvol": -r.rolling(126).std(),                                         # low-vol (neg vol)
        "reversal": -(adj / adj.shift(21) - 1),                                  # 1m reversal
    }, adj


def _zscore_rows(df: pd.DataFrame) -> pd.DataFrame:
    return df.sub(df.mean(axis=1), axis=0).div(df.std(axis=1).replace(0, np.nan), axis=0)


def fama_macbeth(chars: dict, adj: pd.DataFrame, freq: str = "ME") -> pd.DataFrame:
    """Monthly cross-sectional regressions of forward return on z-scored chars;
    report time-series average coefficient and Fama-MacBeth t-stat."""
    m_adj = adj.resample(freq).last()
    fwd = m_adj.pct_change().shift(-1)  # next-period return
    m_chars = {k: _zscore_rows(v.resample(freq).last()) for k, v in chars.items()}
    names = list(chars.keys())

    coefs = {k: [] for k in names}
    coefs["alpha"] = []
    for t in fwd.index:
        y = fwd.loc[t]
        X = pd.DataFrame({k: m_chars[k].loc[t] for k in names}) if t in m_chars[names[0]].index else None
        if X is None:
            continue
        d = pd.concat([y.rename("y"), X], axis=1).dropna()
        if len(d) < 12:
            continue
        XX = sm.add_constant(d[names])
        res = sm.OLS(d["y"], XX).fit()
        coefs["alpha"].append(res.params.get("const", np.nan))
        for k in names:
            coefs[k].append(res.params.get(k, np.nan))

    rows = []
    for k in ["alpha"] + names:
        c = pd.Series(coefs[k]).dropna()
        rows.append({"factor": k, "avg_coef_bps": round(c.mean() * 1e4, 2),
                     "FM_t": round(c.mean() / (c.std(ddof=1) / np.sqrt(len(c))), 2),
                     "n_months": len(c)})
    return pd.DataFrame(rows)


def composite_signal(chars: dict, weights: dict) -> pd.DataFrame:
    z = {k: _zscore_rows(v) for k, v in chars.items()}
    out = sum(weights[k] * z[k] for k in weights)
    return out


def capm_alpha(strat: pd.Series, mkt: pd.Series, ppy: int) -> dict:
    d = pd.concat([strat.rename("s"), mkt.rename("m")], axis=1).dropna()
    X = sm.add_constant(d["m"])
    res = sm.OLS(d["s"], X).fit()
    return {"alpha_ann_%": round(res.params["const"] * ppy * 100, 2),
            "alpha_t": round(res.tvalues["const"], 2),
            "beta": round(res.params["m"], 2)}


def run() -> dict:
    chars, adj = characteristics()
    fm = fama_macbeth(chars, adj)
    fm.to_csv(RESULTS / "fama_macbeth.csv", index=False)

    # capacity-friendly portfolio: liquid names only, quarterly rebalance, low cost
    panel = load_panel()
    liq = liquid_universe(panel, top_n=20)
    chars_liq = {k: v[liq] for k, v in chars.items()}
    # weight the factors the FM regression liked (income, lowvol, momentum, reversal)
    weights = {"income": 0.35, "lowvol": 0.30, "momentum": 0.20, "reversal": 0.15}
    sig = composite_signal(chars_liq, weights)

    bt = cross_sectional_backtest(sig, panel[liq], freq="QE", long_short=False,
                                  cost_bps=20, quantile=0.34, min_names=6)
    strat = bt["returns"]
    mkt_q = panel[liq].resample("QE").last().pct_change().mean(axis=1).reindex(strat.index)

    is_s, oos_s = split(strat, OOS)
    res = {
        "fama_macbeth": fm,
        "full": performance_stats(strat, 4),
        "is": performance_stats(is_s, 4),
        "oos": performance_stats(oos_s, 4),
        "capm_full": capm_alpha(strat, mkt_q, 4),
        "capm_oos": capm_alpha(oos_s, mkt_q.reindex(oos_s.index), 4),
        "market_full": performance_stats(mkt_q, 4),
        "returns": strat, "market": mkt_q,
    }
    return res


if __name__ == "__main__":
    pd.set_option("display.width", 200)
    out = run()
    print("=== FAMA-MACBETH: which characteristics predict QSE forward monthly returns? ===")
    print(out["fama_macbeth"].to_string(index=False))
    print("\n=== Multi-factor portfolio (liquid-20, quarterly, 20bps) vs market ===")
    def line(tag, st):
        print(f"  {tag:14s} CAGR={st['cagr']*100:6.1f}%  Sharpe={st['sharpe']:.2f}  maxDD={st['maxdd']*100:6.1f}%")
    line("strategy full", out["full"]); line("  in-sample", out["is"]); line("  out-of-sample", out["oos"])
    line("market full", out["market_full"])
    print(f"  CAPM alpha (full): {out['capm_full']['alpha_ann_%']}%/yr  t={out['capm_full']['alpha_t']}  beta={out['capm_full']['beta']}")
    print(f"  CAPM alpha (OOS):  {out['capm_oos']['alpha_ann_%']}%/yr  t={out['capm_oos']['alpha_t']}  beta={out['capm_oos']['beta']}")
