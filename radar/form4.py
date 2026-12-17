"""Parse SEC Form 4 filings (insider transactions) into tidy rows.

Form 4 is filed within two business days whenever a company insider (officer,
director or 10% owner) trades the company's stock. The XML schema is public:
https://www.sec.gov/info/edgar/specifications/ownershipxmltechspec

We keep only open-market purchases (transaction code "P"). Insiders sell for
many reasons (taxes, diversification), but they buy with their own money for
one main reason: they think the shares are cheap.
"""
from __future__ import annotations

import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass


@dataclass
class InsiderTrade:
    accession: str
    issuer_cik: str
    ticker: str
    issuer: str
    insider: str
    insider_cik: str
    role: str
    is_director: bool
    is_officer: bool
    title: str
    date: str
    code: str
    shares: float
    price: float
    value: float
    owned_after: float

    def to_dict(self):
        return asdict(self)


def _text(node, path, default=""):
    el = node.find(path)
    if el is None:
        return default
    v = el.find("value")
    return ((v.text if v is not None else el.text) or default).strip()


def _flag(node, path):
    return _text(node, path, "0").lower() in {"1", "true"}


def role_of(is_director, is_officer, title, ten_pct):
    t = title.lower()
    if "chief executive" in t or t.startswith("ceo") or "ceo" in t.split():
        return "CEO"
    if "chief financial" in t or "cfo" in t.split():
        return "CFO"
    if is_officer:
        return "Officer"
    if is_director:
        return "Director"
    return "10% owner" if ten_pct else "Other"


def parse_form4(xml_text: str, accession: str = "") -> list[InsiderTrade]:
    root = ET.fromstring(xml_text)
    issuer = root.find("issuer")
    issuer_cik = _text(issuer, "issuerCik")
    ticker = _text(issuer, "issuerTradingSymbol").upper()
    issuer_name = _text(issuer, "issuerName")
    trades = []
    for owner in root.findall("reportingOwner"):
        rid = owner.find("reportingOwnerId")
        rel = owner.find("reportingOwnerRelationship")
        is_dir, is_off = _flag(rel, "isDirector"), _flag(rel, "isOfficer")
        title = _text(rel, "officerTitle")
        role = role_of(is_dir, is_off, title, _flag(rel, "isTenPercentOwner"))
        for tx in root.findall("nonDerivativeTable/nonDerivativeTransaction"):
            code = _text(tx, "transactionCoding/transactionCode")
            ad = _text(tx, "transactionAmounts/transactionAcquiredDisposedCode")
            if code != "P" or ad != "A":
                continue
            shares = float(_text(tx, "transactionAmounts/transactionShares", "0") or 0)
            price = float(_text(tx, "transactionAmounts/transactionPricePerShare", "0") or 0)
            trades.append(InsiderTrade(
                accession=accession, issuer_cik=issuer_cik, ticker=ticker, issuer=issuer_name,
                insider=_text(rid, "rptOwnerName"), insider_cik=_text(rid, "rptOwnerCik"),
                role=role, is_director=is_dir, is_officer=is_off, title=title,
                date=_text(tx, "transactionDate"), code=code, shares=shares, price=price,
                value=round(shares * price, 2),
                owned_after=float(_text(tx, "postTransactionAmounts/sharesOwnedFollowingTransaction", "0") or 0),
            ))
    return trades
