"""Synthetic Form 4 XML for fictional companies, so the radar runs offline.

The XML follows the real Form 4 schema, so the demo exercises the same parser
that handles live EDGAR filings.
"""
from __future__ import annotations

import random

TEMPLATE = """<?xml version="1.0"?>
<ownershipDocument>
  <documentType>4</documentType>
  <issuer><issuerCik>{icik}</issuerCik><issuerName>{issuer}</issuerName><issuerTradingSymbol>{ticker}</issuerTradingSymbol></issuer>
  <reportingOwner>
    <reportingOwnerId><rptOwnerCik>{ocik}</rptOwnerCik><rptOwnerName>{owner}</rptOwnerName></reportingOwnerId>
    <reportingOwnerRelationship><isDirector>{dir}</isDirector><isOfficer>{off}</isOfficer><isTenPercentOwner>0</isTenPercentOwner><officerTitle>{title}</officerTitle></reportingOwnerRelationship>
  </reportingOwner>
  <nonDerivativeTable>
    <nonDerivativeTransaction>
      <securityTitle><value>Common Stock</value></securityTitle>
      <transactionDate><value>{date}</value></transactionDate>
      <transactionCoding><transactionFormType>4</transactionFormType><transactionCode>{code}</transactionCode></transactionCoding>
      <transactionAmounts>
        <transactionShares><value>{shares}</value></transactionShares>
        <transactionPricePerShare><value>{price}</value></transactionPricePerShare>
        <transactionAcquiredDisposedCode><value>{ad}</value></transactionAcquiredDisposedCode>
      </transactionAmounts>
      <postTransactionAmounts><sharesOwnedFollowingTransaction><value>{after}</value></sharesOwnedFollowingTransaction></postTransactionAmounts>
    </nonDerivativeTransaction>
  </nonDerivativeTable>
</ownershipDocument>"""

COMPANIES = [("DEMA", "Demo Alpha Holdings (fictional)", 21.5), ("DEMB", "Demo Beta Systems (fictional)", 64.0),
             ("DEMC", "Demo Gamma Retail (fictional)", 8.2), ("DEMD", "Demo Delta Energy (fictional)", 33.0)]
PEOPLE = [("Chief Executive Officer", 0, 1), ("Chief Financial Officer", 0, 1), ("Chief Operating Officer", 0, 1),
          ("", 1, 0), ("", 1, 0), ("", 1, 0)]


def form4_xml(ticker, issuer, icik, owner, ocik, title, is_dir, is_off, date, shares, price, after, code="P", ad="A"):
    return TEMPLATE.format(ticker=ticker, issuer=issuer, icik=icik, owner=owner, ocik=ocik, title=title,
                           dir=is_dir, off=is_off, date=date, shares=shares, price=price, after=after,
                           code=code, ad=ad)


def demo_filings(seed: int = 4):
    """Yield (accession, xml). DEMA and DEMC get planted clusters; the rest are scattered noise."""
    rng = random.Random(seed)
    n = 0
    for c_i, (ticker, issuer, price) in enumerate(COMPANIES):
        icik = f"{900000 + c_i}"
        clustered = ticker in {"DEMA", "DEMC"}
        insiders = PEOPLE[: (4 if ticker == "DEMA" else 3)] if clustered else PEOPLE
        for p_i, (title, is_dir, is_off) in enumerate(insiders):
            name = f"Insider {ticker}-{p_i + 1}"
            day = (5 + p_i * 3) if clustered else rng.randint(1, 90)
            month, dom = 9 + (day - 1) // 30, (day - 1) % 30 + 1
            shares = rng.choice([2000, 5000, 10000, 20000]) if clustered else rng.choice([300, 800, 1500])
            code = "P" if clustered or rng.random() < 0.4 else "S"
            n += 1
            yield f"0000{icik}-26-{n:06d}", form4_xml(
                ticker, issuer, icik, name, f"{1800000 + c_i * 10 + p_i}", title, is_dir, is_off,
                f"2026-{month:02d}-{dom:02d}", shares, round(price * rng.uniform(.95, 1.05), 2),
                shares * rng.randint(2, 6), code=code, ad="A" if code == "P" else "D")
