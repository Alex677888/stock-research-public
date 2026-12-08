"""Build a shared, public-domain economic and regulatory research snapshot."""
import argparse
import json
import os
import sys
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from analysis import Models
from market import approved, forecast_log
from macro import observations
from fundamentals import annual_facts
from listings import directory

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
    for attempt in range(3):
        try:
            if url.startswith("https://data.sec.gov/"):time.sleep(.25)
            with urlopen(request,timeout=18) as response:
                body=response.read(12_000_001)
                if len(body)>12_000_000:raise ValueError("response too large")
                return body
        except HTTPError as exc:
            if exc.code not in (500,502,503,504) or exc.headers.get("Retry-After") or attempt==2:
                raise
        except (URLError,TimeoutError,ConnectionError):
            if attempt==2:raise
        time.sleep(2**attempt)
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
    blocked_sec=0
    def load(key,previous,fn,ttl=0,sec=False):
        nonlocal blocked_sec
        info=state.get(key,{})
        clock=time.time()
        if clock<max(info.get("retry",0),info.get("ok",0)+ttl):return previous
        if sec and clock<blocked_sec:
            state[key]={**info,"status":"SEC 冷却 · 沿用缓存","retry":blocked_sec}
            return previous
        try:
            result=fn()
            state[key]={"ok":int(time.time()),"status":"正常"}
            return result
        except Exception as exc:
            delay=900
            if isinstance(exc,HTTPError):
                raw=exc.headers.get('Retry-After','')
                if raw.isdigit():delay=max(delay,int(raw))
                elif raw:
                    try:delay=max(delay,int(parsedate_to_datetime(raw).timestamp()-clock))
                    except ValueError:pass
                if exc.code in (429,403):
                    delay=max(3600,delay)
                    if sec:blocked_sec=int(clock+delay)
            state[key]={**info,"status":"沿用上次记录 · "+type(exc).__name__,"retry":int(clock+delay)}
            return previous
    past_listings={s["symbol"]:s["listing"] for s in old.get("stocks",[]) if s.get("listing")}
    listings=load("Nasdaq Trader 目录",past_listings,lambda:directory(get),6*3600)
    listing_state=state["Nasdaq Trader 目录"]
    state["Nasdaq Trader 目录"]["coverage"]=sum(x["status"]=="verified" for x in listings.values())
    stocks=[]
    for symbol,(name,cik,tv) in ISSUERS.items():
        prior=next((x for x in old.get("stocks",[]) if x["symbol"]==symbol),{})
        def filings():
            doc=json.loads(get(f"https://data.sec.gov/submissions/CIK{cik:010}.json"))
            if int(doc["cik"])!=cik:raise ValueError("issuer mismatch")
            r=doc["filings"]["recent"]
            return [dict(date=d,form=f,label=FORMS.get(f,"监管文件"),url=f"https://www.sec.gov/Archives/edgar/data/{cik}/{a.replace('-','')}/{a}-index.htm") for d,f,a in zip(r["filingDate"],r["form"],r["accessionNumber"])][:8]
        records=load(symbol,prior.get("filings",[]),filings,sec=True)
        fundamentals=[]
        if symbol not in ("SPY","QQQ"):
            fundamentals=load(symbol+" 年报",prior.get("fundamentals",[]),lambda:annual_facts(get,cik),86400,sec=True)
        listing=dict(listings.get(symbol,{"status":"unavailable"}))
        if listing_state.get("retry"):
            listing["cached"]=True
        if listing.get("observed") and datetime.fromisoformat(now)-datetime.fromisoformat(listing["observed"])>timedelta(days=7):
            listing["status"]="stale"
        stocks.append(dict(symbol=symbol,name=name,tv=tv,filings=records,fundamentals=fundamentals,listing=listing))
    def feed():
        past={item['title']:item for item in old.get("news",[])}
        models=None
        model_unavailable=False
        items=[]
        for el in ET.fromstring(get(FED)).findall(".//item")[:10]:
            title=el.findtext("title","").strip()
            if not title:continue
            url=el.findtext("link","")
            if not url.startswith("https://www.federalreserve.gov/"):continue
            published=parsedate_to_datetime(el.findtext("pubDate")).astimezone(timezone.utc)
            if title in past and past[title].get('zh') and past[title].get('tone'):
                items.append({**past[title],"published":published.isoformat()});continue
            item=dict(title=title,url=url,date=published.date().isoformat(),published=published.isoformat())
            if model_unavailable:
                items.append(item)
                continue
            try:
                if models is None:models=Models()
                item["zh"],item["tone"],_,_=models.analyze(title)
            except (ImportError,OSError,RuntimeError,ValueError):
                model_unavailable=True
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
    if news and any(not n.get("zh") or not n.get("tone") for n in news):
        state["新闻 AI"]={"status":"部分标题待翻译或分类"}
    elif news:
        state["新闻 AI"]={"status":"当前标题已翻译并分类","ok":state["Federal Reserve"]["ok"]}
    macro.update(load("FRED 宏观批次",{k:v for k,v in old.get("macro",{}).items() if k not in SERIES},
                      lambda:observations(get),6*3600))
    market={}
    url=os.getenv("APPROVED_OHLC_URL","")
    rights=os.getenv("OHLC_LICENSE_URL","")
    eligible=[s["symbol"] for s in stocks if s["listing"]["status"]=="verified"]
    if url and rights and eligible:
        previous={k:v for k,v in old.get("market",{}).items()
                  if k in eligible and v.get("source")==url and v.get("license")==rights}
        market=load("公开日线",previous,lambda:approved(get,url,rights,eligible),3600)
        state["公开日线"]["coverage"]=len(market)
        state["公开日线"]["missing"]=[s for s in ISSUERS if s not in market]
    else:
        state["公开日线"]={"status":"未配置获准再分发的数据源" if not (url and rights) else "证券身份未核实",
                          "coverage":0,"missing":list(ISSUERS)}
    prior_forecasts=old.get("forecasts",{})
    forecasts=forecast_log(prior_forecasts,market,now)
    date=now[:10]
    reports=list(old.get("reports",[]))
    body=[f"{s['symbol']} 最近披露：{s['filings'][0]['date']} {s['filings'][0]['label']}（{s['filings'][0]['form']}）" for s in stocks if s['filings']]
    for symbol,quote in market.items():
        body.append(f"{symbol} 最近交易日 {quote['bars'][-1][0]}，复权日变动 {quote['technical']['pct']}%。")
    for s in stocks:
        for fact in s["fundamentals"]:
            body.append(f"{s['symbol']} {fact['period']} 财年{fact['label']} {fact['value']:,} 美元（SEC 申报）。")
    if body and not any(r['date']==date for r in reports):
        reports.insert(0,dict(date=date,body=body,macro=[f"{v['label']} {v['value']}（{v['period']}）" for v in macro.values()]))
    required=["Nasdaq Trader 目录",*ISSUERS,*(s+" 年报" for s in ISSUERS if s not in ("SPY","QQQ")),"Federal Reserve",*SERIES,"FRED 宏观批次","新闻 AI"]
    if url and rights:
        required.append("公开日线")
    healthy=all(state.get(k,{}).get("status") in ("正常","当前标题已翻译并分类") for k in required)
    healthy=healthy and len(eligible)==len(ISSUERS) and (not (url and rights) or len(market)==len(ISSUERS))
    operation=dict(status="正常" if healthy else "部分数据缺失或沿用缓存",
        last_success=now if healthy else old.get("operation",{}).get("last_success"),
        trigger=os.getenv("GITHUB_EVENT_NAME","local"),
        run_id=os.getenv("GITHUB_RUN_ID",""))
    write(path,dict(updated=now,stocks=stocks,news=news,macro=macro,reports=reports,sources=state,market=market,operation=operation,forecasts=forecasts))
if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("directory",type=Path)
    collect(parser.parse_args().directory)
