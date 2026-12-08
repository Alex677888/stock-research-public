"""Attributed observations for display only."""
import csv
import io
import math
import zipfile
from datetime import date, timedelta

SERIES = {
    "DCOILWTICO": ("WTI 原油（美元／桶）", "美国能源信息署"),
    "DEXCHUS": ("美元兑人民币（人民币／美元）", "美联储理事会 H.10"),
    "DGS10": ("美国 10 年期国债收益率（%）", "美联储理事会 H.15"),
    "DFEDTARL": ("联邦基金目标区间下限（%）", "美联储理事会"),
    "DFEDTARU": ("联邦基金目标区间上限（%）", "美联储理事会"),
    "VIXCLS": ("VIX 指数（日收盘）", "Cboe"),
}
CSV = "https://fred.stlouisfed.org/graph/fredgraph.csv"

def observations(fetch):
    since = date.today() - timedelta(days=40)
    body = fetch(f"{CSV}?id={','.join(SERIES)}&cosd={since}")
    files = [body]
    if body.startswith(b"PK"):
        with zipfile.ZipFile(io.BytesIO(body)) as bundle:
            files = [bundle.read(info) for info in bundle.infolist()
                     if info.filename.startswith("daily") and info.filename.endswith(".csv")
                     and info.file_size < 2_000_000]
    result = {}
    for blob in files:
        for row in csv.DictReader(io.StringIO(blob.decode("utf-8-sig"))):
            period = row.get("observation_date") or row.get("DATE")
            if not period or date.fromisoformat(period) > date.today():
                continue
            for series, (label, publisher) in SERIES.items():
                value = row.get(series, "")
                if not value or value == "." or not math.isfinite(float(value)):
                    continue
                if series not in result or period >= result[series]["period"]:
                    result[series] = dict(label=label,value=value,period=period,
                        source=publisher+"，经 FRED",url="https://fred.stlouisfed.org/series/"+series)
    if result.keys() != SERIES.keys():
        raise ValueError("macro batch incomplete")
    return result
