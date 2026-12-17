"""Persist trades and clusters with SQLAlchemy: SQLite by default, PostgreSQL via DATABASE_URL."""
from __future__ import annotations

import os

import pandas as pd
from sqlalchemy import create_engine, text

DEFAULT_URL = "sqlite:///insider_radar.db"


def engine(url: str | None = None):
    return create_engine(url or os.environ.get("DATABASE_URL", DEFAULT_URL))


def save_trades(eng, trades: pd.DataFrame) -> int:
    """Insert trades, skipping any (accession, insider, date, shares) already stored."""
    if trades.empty:
        return 0
    key = ["accession", "insider_cik", "date", "shares"]
    try:
        existing = pd.read_sql(text("SELECT accession, insider_cik, date, shares FROM trades"), eng)
        merged = trades.merge(existing.astype(trades[key].dtypes.to_dict()), on=key, how="left", indicator=True)
        new = merged[merged._merge == "left_only"].drop(columns="_merge")
    except Exception:  # first run: table does not exist yet
        new = trades
    new.to_sql("trades", eng, if_exists="append", index=False)
    return len(new)


def load_trades(eng) -> pd.DataFrame:
    try:
        return pd.read_sql(text("SELECT * FROM trades"), eng)
    except Exception:
        return pd.DataFrame()


def save_clusters(eng, clusters: pd.DataFrame) -> None:
    clusters.to_sql("clusters", eng, if_exists="replace", index=False)
