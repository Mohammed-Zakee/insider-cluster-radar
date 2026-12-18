# Insider Cluster-Buy Radar

[![Tests](https://github.com/Mohammed-Zakee/insider-cluster-radar/actions/workflows/tests.yml/badge.svg)](https://github.com/Mohammed-Zakee/insider-cluster-radar/actions/workflows/tests.yml)

Watches **SEC Form 4** filings and sends an alert when **several executives or directors of the same company buy its stock on the open market within a short window**: a *cluster buy*.

Insiders sell for many reasons (taxes, buying a house, diversifying). They **buy** with their own money mostly for one reason: they think the shares are cheap. When three or more of them do it at once, that's one of the most closely studied signals in insider-trading research.

```
$ python scan.py --demo
11 open-market purchases parsed, 11 new, 11 in database

🚨 2 cluster buy(s): ≥3 insiders within 14 days

DEMA   score  50.16 | 4 insiders | $604,980 | 2026-09-05 → 2026-09-14
       Insider DEMA-1 (CEO, $105,400); Insider DEMA-2 (CFO, $415,200); Insider DEMA-3 (Officer, …); …
DEMC   score  40.81 | 3 insiders | $162,250 | 2026-09-05 → 2026-09-11
```

*(Demo companies are fictional. Live mode reads real EDGAR filings.)*

## How it works

```
watchlist ─► EDGAR submissions API ─► Form 4 XML ─► parser (keep code "P" purchases)
                                                       │
                                          SQLite / PostgreSQL (deduplicated)
                                                       │
                           sliding window per ticker ─► cluster rule ─► score ─► alerts
```

| Step | File | Details |
| --- | --- | --- |
| Fetch | `radar/edgar.py` | Ticker → CIK lookup, then the company's recent filings. Downloads the raw Form 4 XML, paced to stay under the SEC's 10 requests per second, with the required contact User-Agent |
| Parse | `radar/form4.py` | Reads the official Form 4 XML schema: issuer, insider, role (CEO, CFO, officer, director, 10% owner), date, shares, price and holdings afterwards. Keeps only **open-market purchases** (code `P`, acquired) |
| Store | `radar/store.py` | SQLAlchemy, so **SQLite** works by default and **PostgreSQL** works by setting `DATABASE_URL`. Re-running is safe because duplicate trades are skipped |
| Detect | `radar/clusters.py` | A sliding window per ticker. A cluster needs at least N distinct insiders and a minimum dollar total within the window. Overlapping windows are merged into one cluster |
| Demo | `radar/demo.py` | Builds Form 4 XML for fictional companies, so the same parser and detector run offline |

### Scoring a cluster

```
score = seniority × log10(total $ bought) × (1 + average % increase in each insider's holding)
```

- **Seniority:** CEO counts 2.0, CFO 1.75, other officers 1.25, directors 1.0, and 10% owners 0.75. The CEO and CFO know the most about the business.
- **Size:** dollars matter, but on a log scale, so one very wealthy director can't dominate.
- **Conviction:** a CFO doubling their stake says more than a billionaire adding 0.1%.

## Getting started

```bash
git clone https://github.com/Mohammed-Zakee/insider-cluster-radar.git
cd insider-cluster-radar
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python scan.py --demo                                   # offline demo

export SEC_USER_AGENT="Your Name your@email.com"        # required by the SEC
python scan.py --tickers AAPL MSFT KO PFE --since 2026-06-01
python scan.py --tickers-file watchlist.txt --window 21 --min-insiders 2

export DATABASE_URL=postgresql+psycopg://user:pass@localhost/insiders   # optional
python -m pytest -q
```

| Flag | Default | Meaning |
| --- | --- | --- |
| `--window` | 14 | Days a cluster may span |
| `--min-insiders` | 3 | Distinct insiders required |
| `--min-value` | 100000 | Minimum total dollars bought |
| `--since` | 2026-01-01 | Earliest filing date to fetch |
| `--db` | `sqlite:///insider_radar.db` | Any SQLAlchemy URL |

Run it daily with cron or Task Scheduler to get a fresh list each morning.

## Tests

`tests/test_radar.py` checks that the parser keeps purchases and drops sales, that roles are mapped correctly, that the detector finds exactly the planted clusters and ranks the CEO-and-CFO cluster first, that a too-short window finds nothing, and that re-running doesn't store duplicates.

## Limitations and ideas

- Amended filings (4/A) and filings with several owners are handled simply. Exotic edge cases are skipped and logged.
- **Next step:** an event study that downloads prices (for example with `yfinance`) and measures average returns 30, 60 and 90 days after a cluster against the market. That would show whether the signal held up, rather than assuming it.
- Add email or Telegram alerts, and a Streamlit page that charts each cluster against the share price.

> Educational project. Insider purchases are public information, and this is not investment advice.

## Tech

Python, SEC EDGAR APIs, XML parsing, pandas, SQLAlchemy (SQLite or PostgreSQL), pytest.

## License

MIT, see [LICENSE](LICENSE).

---

Built by **Mohammed Zakee (Zakee Nowfal)**, AI undergraduate at SLIIT, working in Sri Lankan fintech · [Portfolio](https://mohammed-zakee.github.io/Portfolio/) · [LinkedIn](https://www.linkedin.com/in/mohammed-zakee/)
