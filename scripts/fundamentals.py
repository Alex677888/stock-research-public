"""Public reported figures from matching annual SEC submissions."""
import json
from datetime import date
from math import isfinite

CONCEPTS = {
    "营业收入": ("RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues", "SalesRevenueNet"),
    "净利润": ("NetIncomeLoss", "ProfitLoss"),
    "资产总额": ("Assets",),
}

def annual_facts(fetch, cik):
    doc = json.loads(fetch(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010}.json"))
    if int(doc["cik"]) != cik:
        raise ValueError("issuer mismatch")
    facts = doc["facts"].get("us-gaap", {})
    records = []
    for label, tags in CONCEPTS.items():
        available = []
        for tag in tags:
            for point in facts.get(tag, {}).get("units", {}).get("USD", []):
                if point.get("form") not in ("10-K","10-K/A") or point.get("fp")!="FY":
                    continue
                if label != "资产总额":
                    days = (date.fromisoformat(point["end"]) - date.fromisoformat(point["start"])).days
                    if not 350 <= days <= 380:
                        continue
                if isfinite(point["val"]):
                    available.append(point)
        if available:
            p = max(available, key=lambda r: (r["end"],r["filed"]))
            accession = p["accn"]
            records.append(dict(label=label,value=p["val"],period=p["end"],filed=p["filed"],
                url=f"https://www.sec.gov/Archives/edgar/data/{cik}/{accession.replace('-','')}/{accession}-index.htm"))
    return records
