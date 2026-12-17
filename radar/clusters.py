"""Find cluster buys: several different insiders buying the same stock at once.

One insider buying can be noise. Three or more independent insiders putting
their own money in within a couple of weeks is a much stronger signal, and the
academic literature on insider trading finds clustered purchases are the most
informative kind (e.g. Alldredge & Blank, 2019).

Score = breadth x conviction x seniority:
  * breadth     number of distinct insiders in the window
  * conviction  log of total dollars bought, and the average % increase in
                each insider's holding
  * seniority   CEO and CFO purchases count more than directors'
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

ROLE_WEIGHT = {"CEO": 2.0, "CFO": 1.75, "Officer": 1.25, "Director": 1.0, "10% owner": 0.75, "Other": 0.5}


@dataclass
class ClusterRule:
    window_days: int = 14
    min_insiders: int = 3
    min_total_value: float = 100_000.0


def find_clusters(trades: pd.DataFrame, rule: ClusterRule = ClusterRule()) -> pd.DataFrame:
    """Return one row per cluster (maximal run of qualifying windows per ticker)."""
    if trades.empty:
        return pd.DataFrame()
    df = trades.copy()
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values(["ticker", "date"])
    out = []
    for ticker, g in df.groupby("ticker"):
        g = g.reset_index(drop=True)
        start = 0
        current = None
        for end in range(len(g)):
            while g.date[end] - g.date[start] > pd.Timedelta(days=rule.window_days):
                start += 1
            win = g.iloc[start:end + 1]
            if win.insider_cik.nunique() >= rule.min_insiders and win.value.sum() >= rule.min_total_value:
                if current is not None and win.date.min() <= current.date.max():
                    current = pd.concat([current, win]).drop_duplicates()
                else:
                    if current is not None:
                        out.append(_summarise(ticker, current))
                    current = win
        if current is not None:
            out.append(_summarise(ticker, current))
    if not out:
        return pd.DataFrame()
    return pd.DataFrame(out).sort_values("score", ascending=False).reset_index(drop=True)


def _summarise(ticker: str, w: pd.DataFrame) -> dict:
    per_insider = w.groupby("insider_cik").agg(insider=("insider", "first"), role=("role", "first"),
                                                value=("value", "sum"), shares=("shares", "sum"),
                                                owned_after=("owned_after", "last"))
    before = (per_insider.owned_after - per_insider.shares).clip(lower=1)
    pct_increase = (per_insider.shares / before).clip(upper=5).mean()
    seniority = per_insider.role.map(ROLE_WEIGHT).fillna(0.5).sum()
    total = w.value.sum()
    score = seniority * np.log10(max(total, 10)) * (1 + pct_increase)
    return {
        "ticker": ticker,
        "issuer": w.issuer.iloc[0],
        "start": w.date.min().date().isoformat(),
        "end": w.date.max().date().isoformat(),
        "insiders": len(per_insider),
        "roles": ", ".join(sorted(per_insider.role, key=lambda r: -ROLE_WEIGHT.get(r, 0))),
        "total_value": round(float(total), 2),
        "avg_holding_increase": round(float(pct_increase), 3),
        "score": round(float(score), 2),
        "who": "; ".join(f"{r.insider} ({r.role}, ${r.value:,.0f})" for r in per_insider.itertuples()),
    }
