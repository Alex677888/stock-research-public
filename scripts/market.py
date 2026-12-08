"""Optional pre-approved public end-of-day OHLC feed; never uses private quotes."""
from datetime import date, datetime, time, timedelta, timezone
from math import isfinite
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo
import json
from analysis import technical
from forecasts import historical

NY = ZoneInfo("America/New_York")

def approved(fetch,url,license_url,symbols,now=None):
    now = now or datetime.now(timezone.utc)
    if not all(urlsplit(x).scheme=="https" and urlsplit(x).netloc and not urlsplit(x).username and not urlsplit(x).password and not urlsplit(x).query and not urlsplit(x).fragment for x in (url,license_url)):
        raise ValueError("public URLs required")
    payload=json.loads(fetch(url))
    if not isinstance(payload,dict):raise ValueError("stock feeds must be keyed by symbol")
    result={}
    for symbol in symbols:
        raw=payload.get(symbol,[])
        if not raw:continue
        bars=[]
        for row in raw[-360:]:
            d=date.fromisoformat(row["day"])
            values=[row[k] for k in ("open","high","low","close","adjusted")]
            if any(isinstance(v,bool) or not isinstance(v,(int,float)) for v in values):
                raise ValueError("price must be numeric")
            o,h,l,c,adj=values
            volume=row.get("volume")
            if volume is not None and (type(volume) is not int or volume<0):
                raise ValueError("invalid daily volume")
            if (d.weekday()>=5 or datetime.combine(d,time(16),NY)>now
                or not all(isfinite(v) and v>0 for v in values)
                or l>min(o,c) or h<max(o,c) or (bars and row["day"]<=bars[-1][0])):
                raise ValueError("invalid or incomplete daily bar")
            bars.append([d.isoformat(),o,h,l,c,adj,volume])
        history=[(b[0],b[4],b[5]) for b in bars]
        result[symbol]=dict(bars=bars[-252:],technical=technical(history),backtest=historical(history),license=license_url,source=url)
    if not result:raise ValueError("no bars")
    return result

HORIZONS = (1, 5, 21)
FLAT_BAND = 0.5

def direction(value):
    if value > FLAT_BAND:
        return "上涨"
    if value < -FLAT_BAND:
        return "下跌"
    return "震荡"

def forecast_log(previous, market, now):
    stamp = datetime.fromisoformat(now)
    book = {}
    for symbol, quote in market.items():
        bars = quote["bars"]
        days = [b[0] for b in bars]
        records = {k:dict(v) for k,v in previous.get(symbol,{}).items()
                   if v.get("source")==quote["source"] and v.get("license")==quote["license"]}
        for record in records.values():
            if record.get("actual") is not None or record.get("invalid") or record["day"] not in days:
                continue
            i = days.index(record["day"])
            if i + 1 >= len(days):
                continue
            next_open = datetime.combine(date.fromisoformat(days[i+1]),time(9,30),NY)
            if datetime.fromisoformat(record["issued"]) >= next_open:
                record["invalid"] = True
            elif i + record["horizon"] < len(days):
                target = bars[i+record["horizon"]]
                actual = 100 * (target[5] / bars[i][5] - 1)
                record.update(actual=round(actual,4),outcome=direction(actual),end=target[0])
        latest = date.fromisoformat(days[-1])
        close = datetime.combine(latest,time(16),NY)
        if close <= stamp and stamp-close <= timedelta(hours=18):
            for n in HORIZONS:
                if len(bars) <= n:
                    continue
                momentum = 100 * (bars[-1][5] / bars[-1-n][5] - 1)
                records.setdefault(f"{latest}:{n}",dict(day=days[-1],horizon=n,issued=now,
                    signal=direction(momentum),basis=round(momentum,4),
                    source=quote["source"],license=quote["license"]))
        book[symbol]=dict(sorted(records.items(),reverse=True)[:1080])
    return book
