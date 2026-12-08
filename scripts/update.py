"""Build a shared, public-domain economic and regulatory research snapshot."""
import argparse
import json
import os
import sys
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from analysis import Models
from market import approved

ISSUERS = {
    "KO": ("可口可乐",21344,"NYSE:KO"), "ANT": ("Anthropic",2130357,"NASDAQ:ANT"),
    "SPCX": ("SpaceX",1181412,"NASDAQ:SPCX"), "SPY": ("SPDR S&P 500 ETF",884394,"AMEX:SPY"),
    "AAPL": ("苹果",320193,"NASDAQ:AAPL"), "QQQ": ("Invesco QQQ",1067839,"NASDAQ:QQQ"),
    "NVDA": ("英伟达",1045810,"NASDAQ:NVDA")}
SERIES={"CUUR0000SA0":"美国 CPI（未季调指数）","LNS14000000":"美国失业率（季调，%）"}
FORMS={"8-K":"重大事项公告","10-Q":"季度报告","10-K":"年度报告","4":"内部人交易申报","NPORT-P":"基金投资组合申报","N-CSR":"基金股东报告","424B4":"最终招股说明书"}
FED="https://www.federalreserve.gov/feeds/press_all.xml"
def get(url):
    request=Request(url,headers={"User-Agent":"Equity Research Monitor (https://github.com/Alex677888/stock-research-public)"})
    with urlopen(request,timeout=18) as response:return response.read(8_000_000)
def stamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")
def write(path,obj):
    temp=path.with_suffix(".tmp")
    temp.write_text(json.dumps(obj,ensure_ascii=False,separators=(",",":"))+"\n")
    temp.replace(path)
def collect(folder):
    folder.mkdir(parents=True,exist_ok=True)
    path=folder/"snapshot.json"
    old=json.loads(path.read_text()) if path.exists() else {}
    now=stamp()
    state=dict(old.get("sources",{}))
    def load(key,previous,fn,ttl=0):
        info=state.get(key,{})
        clock=time.time()
        if clock<max(info.get("retry",0),info.get("ok",0)+ttl):return previous
        try:
            result=fn()
            state[key]={"ok":int(clock),"status":"正常"}
            return result
        except Exception as exc:
            delay=900
            if isinstance(exc,HTTPError):
                raw=exc.headers.get('Retry-After','')
                if raw.isdigit():delay=max(delay,int(raw))
                elif raw:
                    try:delay=max(delay,int(parsedate_to_datetime(raw).timestamp()-clock))
                    except ValueError:pass
                if exc.code in (429,403):delay=max(3600,delay)
            state[key]={**info,"status":"沿用上次记录 · "+type(exc).__name__,"retry":int(clock+delay)}
            return previous
    stocks=[]
    for symbol,(name,cik,tv) in ISSUERS.items():
        prior=next((x for x in old.get("stocks",[]) if x["symbol"]==symbol),{})
        def filings():
            time.sleep(.2)
            doc=json.loads(get(f"https://data.sec.gov/submissions/CIK{cik:010}.json"))
            if int(doc["cik"])!=cik:raise ValueError("issuer mismatch")
            r=doc["filings"]["recent"]
            return [dict(date=d,form=f,label=FORMS.get(f,"监管文件"),url=f"https://www.sec.gov/Archives/edgar/data/{cik}/{a.replace('-','')}/{a}-index.htm") for d,f,a in zip(r["filingDate"],r["form"],r["accessionNumber"])][:8]
        records=load(symbol,prior.get("filings",[]),filings)
        stocks.append(dict(symbol=symbol,name=name,tv=tv,filings=records))
    def feed():
        past={item['title']:item for item in old.get("news",[])}
        models=None
        items=[]
        for el in ET.fromstring(get(FED)).findall(".//item")[:10]:
            title=el.findtext("title")
            url=el.findtext("link","")
            if not url.startswith("https://www.federalreserve.gov/"):continue
            if title in past and past[title].get('zh'):
                items.append(past[title]);continue
            item=dict(title=title,url=url,date=parsedate_to_datetime(el.findtext("pubDate")).date().isoformat())
            try:
                if models is None:models=Models()
                item["zh"],item["tone"],_,_=models.analyze(title)
            except (ImportError,OSError,RuntimeError,ValueError):item["zh"]=""
            items.append(item)
        if not items:raise ValueError("empty feed")
        return items
    news=load("Federal Reserve",old.get("news",[]),feed)
    macro={}
    for series,label in SERIES.items():
        def indicator():
            blob=json.loads(get("https://api.bls.gov/publicAPI/v2/timeseries/data/"+series))
            if blob["status"]!="REQUEST_SUCCEEDED":raise ValueError("BLS")
            point=blob["Results"]["series"][0]["data"][0]
            return dict(label=label,value=point["value"],period=point["year"]+"-"+point["period"][1:],url="https://data.bls.gov/timeseries/"+series)
        val=load(series,old.get("macro",{}).get(series),indicator,6*3600)
        if val:macro[series]=val
    market={}
    url=os.getenv("APPROVED_OHLC_URL","")
    rights=os.getenv("OHLC_LICENSE_URL","")
    if url and rights:
        previous={k:v for k,v in old.get("market",{}).items() if v.get("source")==url and v.get("license")==rights}
        market=load("公开日线",previous,lambda:approved(get,url,rights,ISSUERS),3600)
    date=now[:10]
    reports=list(old.get("reports",[]))
    body=[f"{s['symbol']} 最近披露：{s['filings'][0]['date']} {s['filings'][0]['label']}（{s['filings'][0]['form']}）" for s in stocks if s['filings']]
    for symbol,quote in market.items():
        body.append(f"{symbol} 最近交易日 {quote['bars'][-1][0]}，复权日变动 {quote['technical']['pct']}%。")
    if body and not any(r['date']==date for r in reports):
        reports.insert(0,dict(date=date,body=body,macro=[f"{v['label']} {v['value']}（{v['period']}）" for v in macro.values()]))
    write(path,dict(updated=now,stocks=stocks,news=news,macro=macro,reports=reports,sources=state,market=market))
if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("directory",type=Path)
    collect(parser.parse_args().directory)
