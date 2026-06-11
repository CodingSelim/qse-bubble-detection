# Automating the Portfolio — "Invest and Sit Back"

You now have a robo-advisor loop. This explains how to run it hands-off and the honest limits of
"auto-trading" the QSE.

## The loop (what runs each cycle)

```
refresh data → recompute target weights (factor + income + macro tilt)
            → GSADF bubble safety-check on the market
            → compare to your holdings (data/holdings.json)
            → write reports/updates/portfolio_update_<date>.md  (BUY / TRIM / SELL)
```

Run it manually any time:
```
PYTHONPATH=src python -m prediction.monitor          # uses cached prices
PYTHONPATH=src python -c "from prediction.monitor import run_monitor; run_monitor(refresh=True)"  # re-download first
```

## Your holdings file

Edit `data/holdings.json` with your real positions as percent weights, e.g.:
```json
{ "QNBK.QA": 20.0, "IQCD.QA": 10.0, "QEWS.QA": 5.0 }
```
The monitor then prints exactly what to BUY/TRIM/SELL to reach the targets (3% drift band).

## How to schedule it (pick one)

**A. Claude Code scheduled agent (the "AI" way).** Ask Claude: *"/schedule run the QSE portfolio
monitor every Sunday 8am and message me the update."* It will run `prediction.monitor`, read the
dated report, and send you a plain-language summary + trade list. This is the most "AI-linked"
option — Claude reads the numbers and explains them each week.

**B. Windows Task Scheduler (always-on, no AI).**
```
Program:   C:\Users\selim\dev\learningpt2\.venv\Scripts\python.exe
Arguments: -m prediction.monitor
Start in:  C:\Users\selim\dev\learningpt2\src
Trigger:   Weekly, Sunday 08:00
```
(Set the env var `PYTHONPATH` to the `src` folder, or keep "Start in" = `src`.)

**C. Cron (Mac/Linux/WSL).**
```
0 8 * * 0  cd /path/to/prediction && PYTHONPATH=src .venv/bin/python -m prediction.monitor
```

## Recommended cadence

- **Rebalance quarterly** (matches the backtest; low turnover, low cost). Monthly check-ins are fine
  for the bubble flag, but only trade on the quarterly rebalance unless drift is large.
- Reinvest dividends back into the most-underweight targets.

## The honest part: execution

- The system automates the **decision** (what to hold and trade). It does **not** place orders.
- Qatar retail brokers (e.g. QNB Financial Services, The Group Securities) generally do **not** offer
  public trading APIs, so true end-to-end auto-trading isn't realistically available to retail. The
  practical loop is: **AI generates the target weights + trade list → you place the orders in your
  broker app**, quarterly. With a discretionary managed account, your manager can execute the targets.
- For a fully hands-off, liquid alternative, the **iShares MSCI Qatar ETF (QAT)** trades on Nasdaq and
  can be bought/automated through any normal brokerage — less tailored than this portfolio, but truly
  set-and-forget.

## Safety rails built in

- Every update runs a **GSADF bubble check**; if the market turns explosive you get a ⚠️ flag.
- Position cap 15%, floor 4%, 12-name diversification, ~5.8% income floor.
- Single-country / oil-LNG / geopolitical risk remains — size the whole sleeve accordingly.

> Research, not personalised financial advice. Review every update before trading; consult a licensed
> advisor for real capital.
```
