"""Download recent Form 4 filings for a list of tickers from SEC EDGAR."""
from __future__ import annotations

import os
import time

import requests

from .form4 import InsiderTrade, parse_form4

TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{cik:010d}.json"
DOC_URL = "https://www.sec.gov/Archives/edgar/data/{cik}/{acc}/{doc}"


class Edgar:
    """Small polite client: SEC asks for <= 10 requests/second and a contact User-Agent."""

    def __init__(self, user_agent: str | None = None, pause: float = 0.15):
        ua = user_agent or os.environ.get("SEC_USER_AGENT")
        if not ua:
            raise RuntimeError("Set SEC_USER_AGENT='Your Name your@email.com' (SEC fair-access policy)")
        self.s = requests.Session()
        self.s.headers.update({"User-Agent": ua, "Accept-Encoding": "gzip, deflate"})
        self.pause = pause
        self._tickers = None

    def get(self, url, retries: int = 3):
        """GET with pacing, plus backoff on rate limiting (429) and transient server errors."""
        for attempt in range(retries + 1):
            time.sleep(self.pause)
            r = self.s.get(url, timeout=30)
            if r.status_code in (429, 500, 502, 503, 504) and attempt < retries:
                wait = r.headers.get("Retry-After")
                time.sleep(float(wait) if wait and wait.isdigit() else 2 ** attempt)
                continue
            r.raise_for_status()
            return r

    def cik(self, ticker: str) -> int:
        if self._tickers is None:
            self._tickers = {v["ticker"].upper(): int(v["cik_str"]) for v in self.get(TICKERS_URL).json().values()}
        try:
            return self._tickers[ticker.upper()]
        except KeyError:
            raise LookupError(f"{ticker} is not in the SEC ticker list") from None

    def form4_trades(self, ticker: str, since: str) -> list[InsiderTrade]:
        """All open-market purchases reported on Form 4 since a date (YYYY-MM-DD)."""
        cik = self.cik(ticker)
        recent = self.get(SUBMISSIONS_URL.format(cik=cik)).json()["filings"]["recent"]
        trades = []
        for form, acc, doc, filed in zip(recent["form"], recent["accessionNumber"],
                                         recent["primaryDocument"], recent["filingDate"]):
            if form != "4" or filed < since:
                continue
            raw_doc = doc.split("/")[-1]  # primaryDocument points at the XSL-rendered view
            url = DOC_URL.format(cik=cik, acc=acc.replace("-", ""), doc=raw_doc)
            try:
                trades += parse_form4(self.get(url).text, accession=acc)
            except Exception as e:  # malformed or non-standard filings are rare; skip them
                print(f"  skip {acc}: {e}")
        return trades
