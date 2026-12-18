"""Scan Form 4 filings, store purchases and raise cluster-buy alerts.

    python scan.py --demo                                   # offline, fictional companies
    python scan.py --tickers AAPL MSFT KO PFE --since 2026-06-01   # live EDGAR
    python scan.py --tickers-file watchlist.txt --window 21 --min-insiders 2
"""
import argparse

import pandas as pd
import requests

from radar import ClusterRule, find_clusters, parse_form4
from radar.store import engine, load_trades, save_clusters, save_trades


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--demo", action="store_true")
    p.add_argument("--tickers", nargs="*", default=[])
    p.add_argument("--tickers-file")
    p.add_argument("--since", default="2026-01-01")
    p.add_argument("--window", type=int, default=14, help="days")
    p.add_argument("--min-insiders", type=int, default=3)
    p.add_argument("--min-value", type=float, default=100_000)
    p.add_argument("--db", help="SQLAlchemy URL (default sqlite:///insider_radar.db or $DATABASE_URL)")
    args = p.parse_args()

    trades = []
    if args.demo:
        from radar.demo import demo_filings
        for acc, xml in demo_filings():
            trades += parse_form4(xml, acc)
    else:
        from radar.edgar import Edgar
        tickers = list(args.tickers)
        if args.tickers_file:
            with open(args.tickers_file) as fh:  # one ticker per line; '#' starts a comment
                tickers += [line.split("#")[0].strip() for line in fh if line.split("#")[0].strip()]
        ed = Edgar()
        for t in tickers:
            print(f"scanning {t}…")
            try:
                trades += ed.form4_trades(t, args.since)
            except (LookupError, requests.RequestException) as e:  # one bad ticker shouldn't stop the scan
                print(f"  skip {t}: {e}")

    df = pd.DataFrame([t.to_dict() for t in trades])
    eng = engine(args.db or ("sqlite:///demo_radar.db" if args.demo else None))
    added = save_trades(eng, df)
    all_trades = load_trades(eng)
    print(f"{len(df)} open-market purchases parsed, {added} new, {len(all_trades)} in database")

    rule = ClusterRule(args.window, args.min_insiders, args.min_value)
    clusters = find_clusters(all_trades, rule)
    if clusters.empty:
        print("No cluster buys found with the current rule.")
        return
    save_clusters(eng, clusters)
    print(f"\n🚨 {len(clusters)} cluster buy(s): ≥{rule.min_insiders} insiders within {rule.window_days} days\n")
    for c in clusters.itertuples():
        print(f"{c.ticker:6} score {c.score:6.2f} | {c.insiders} insiders | ${c.total_value:,.0f} | {c.start} → {c.end}")
        print(f"       {c.who}\n")


if __name__ == "__main__":
    main()
