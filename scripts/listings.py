"""Verify watchlist identities with the operator's consolidated directory."""
import csv
import io
import re
from datetime import datetime
from zoneinfo import ZoneInfo

DIRECTORY = "https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqtraded.txt"
EXCHANGES = {"N":"New York Stock Exchange","P":"NYSE Arca","Q":"Nasdaq"}
IDENTITIES = {
    "KO":("coca.cola company","N","N"),
    "ANT":("anthropic, pbc","Q","N"),
    "SPCX":("space exploration technologies","Q","N"),
    "SPY":("spdr s&p 500 etf trust","P","Y"),
    "AAPL":("apple inc","Q","N"),
    "QQQ":("invesco qqq trust","Q","Y"),
    "NVDA":("nvidia corporation","Q","N"),
}

def directory(fetch):
    lines=fetch(DIRECTORY).decode("utf-8-sig").splitlines()
    if len(lines)<3 or not lines[-1].startswith("File Creation Time: "):
        raise ValueError("listing directory incomplete")
    created=datetime.strptime(lines[-1].split("|",1)[0].removeprefix("File Creation Time: "),"%m%d%Y%H:%M")
    created=created.replace(tzinfo=ZoneInfo("America/New_York")).isoformat()
    reader=csv.DictReader(io.StringIO("\n".join(lines[:-1])),delimiter="|")
    required={"Symbol","Security Name","Listing Exchange","ETF","Test Issue","Nasdaq Traded"}
    if not required.issubset(reader.fieldnames or ()):
        raise ValueError("listing directory fields missing")
    listings={}
    for row in reader:
        symbol=row["Symbol"]
        if symbol not in IDENTITIES or row["Test Issue"]!="N":
            continue
        name,exchange,is_etf=IDENTITIES[symbol]
        if symbol in listings:
            raise ValueError("duplicate watchlist symbol in directory")
        matches=(row["Listing Exchange"]==exchange and row["ETF"]==is_etf
                 and row["Nasdaq Traded"]=="Y" and re.search(name,row["Security Name"],re.I))
        listings[symbol]=dict(status="verified" if matches else "mismatch",
            name=row["Security Name"],exchange=EXCHANGES.get(row["Listing Exchange"],"待核实"),
            kind="ETF" if row["ETF"]=="Y" else "普通股",observed=created,url=DIRECTORY)
    for symbol in IDENTITIES:
        if symbol not in listings:
            listings[symbol]=dict(status="missing",observed=created,url=DIRECTORY)
    return listings
