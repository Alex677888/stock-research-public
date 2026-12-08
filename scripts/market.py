"""Optional pre-approved public end-of-day OHLC feed; never uses private quotes."""
from datetime import date
from math import isfinite
from urllib.parse import urlsplit
import json
from analysis import technical
from forecasts import historical

def approved(fetch,url,license_url,symbols):
    if not all(urlsplit(x).scheme=="https" and urlsplit(x).netloc and not urlsplit(x).username and not urlsplit(x).query for x in (url,license_url)):
        raise ValueError("public URLs required")
    payload=json.loads(fetch(url))
    result={}
    for symbol in symbols:
        raw=payload.get(symbol,[])
        if not raw:continue
        bars=[]
        for row in raw[-360:]:
            d=date.fromisoformat(row["day"])
            values=[float(row[k]) for k in ("open","high","low","close","adjusted")]
            o,h,l,c,a=values
            if d>date.today() or not all(isfinite(v) and v>0 for v in values) or l>min(o,c) or h<max(o,c) or (bars and row["day"]<=bars[-1][0]):
                raise ValueError("invalid daily bar")
            bars.append([row["day"],o,h,l,c,a])
        history=[(b[0],b[4],b[5]) for b in bars]
        result[symbol]=dict(bars=bars[-126:],technical=technical(history),backtest=historical(history),license=license_url,source=url)
    if not result:raise ValueError("no bars")
    return result
