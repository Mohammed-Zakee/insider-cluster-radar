import pandas as pd

from radar import ClusterRule, find_clusters, parse_form4
from radar.demo import demo_filings, form4_xml
from radar.store import engine, load_trades, save_trades


def test_parser_keeps_only_open_market_buys():
    buy = form4_xml("XYZ", "XYZ Inc", "1", "Jane Roe", "2", "Chief Executive Officer", 0, 1,
                    "2026-03-02", 10000, 12.5, 50000)
    sell = form4_xml("XYZ", "XYZ Inc", "1", "Jane Roe", "2", "Chief Executive Officer", 0, 1,
                     "2026-03-02", 10000, 12.5, 40000, code="S", ad="D")
    t = parse_form4(buy, "acc1")
    assert len(t) == 1 and t[0].role == "CEO" and t[0].value == 125000.0
    assert parse_form4(sell) == []


def test_roles():
    xml = form4_xml("XYZ", "XYZ Inc", "1", "Sam", "3", "", 1, 0, "2026-03-02", 100, 10, 100)
    assert parse_form4(xml)[0].role == "Director"


def demo_df():
    rows = []
    for acc, xml in demo_filings():
        rows += [t.to_dict() for t in parse_form4(xml, acc)]
    return pd.DataFrame(rows)


def test_demo_finds_planted_clusters_only():
    c = find_clusters(demo_df(), ClusterRule(14, 3, 100_000))
    assert set(c.ticker) == {"DEMA", "DEMC"}
    assert c.iloc[0].ticker == "DEMA"  # four insiders incl. CEO and CFO outrank three


def test_window_matters():
    tight = find_clusters(demo_df(), ClusterRule(3, 3, 0))
    assert tight.empty


def test_store_dedupes(tmp_path):
    eng = engine(f"sqlite:///{tmp_path}/t.db")
    df = demo_df()
    assert save_trades(eng, df) == len(df)
    assert save_trades(eng, df) == 0
    assert len(load_trades(eng)) == len(df)
