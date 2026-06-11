"""prediction — QSE bubble detection CLI.

Usage:
    python main.py run            # full pipeline (data -> GSADF -> reports)
    python main.py fundamentals   # refresh current valuation snapshot
    python main.py score          # combined bubble-risk table
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))


def cmd_run():
    from prediction.pipeline import run

    out = run()
    print(out["summary"].to_string(index=False))
    print("\nArtifacts in data/results/ and reports/")


def cmd_fundamentals():
    from prediction.data.fundamentals import fetch_fundamentals
    from prediction.data.load import load_manifest
    from prediction.data.universe import sector_of

    man = load_manifest()
    syms = [s for s, m in man.items() if m["usable"] and sector_of(s) != "ETF"]
    df = fetch_fundamentals(syms)
    print(df[["trailing_pe", "price_to_book", "dividend_yield"]].to_string())


def cmd_score():
    import pandas as pd

    from prediction.bubble_score import bubble_scores
    from prediction.config import RESULTS
    from prediction.data.fundamentals import load_fundamentals

    summary = pd.read_csv(RESULTS / "psy_summary.csv")
    scores = bubble_scores(summary, load_fundamentals())
    scores.to_csv(RESULTS / "bubble_scores.csv", index=False)
    print(scores.head(15).to_string(index=False))


def cmd_portfolio():
    from prediction.portfolio import portfolio_summary, target_weights

    w = target_weights()
    print(w.to_string(index=False))
    print("\n", portfolio_summary(w))


def cmd_monitor():
    from prediction.monitor import run_monitor

    run_monitor(refresh=False)


def main():
    cmds = {"run": cmd_run, "fundamentals": cmd_fundamentals, "score": cmd_score,
            "portfolio": cmd_portfolio, "monitor": cmd_monitor}
    cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
    fn = cmds.get(cmd)
    if fn is None:
        print(__doc__)
        sys.exit(1)
    fn()


if __name__ == "__main__":
    main()
