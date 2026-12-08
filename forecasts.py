"""Direction of next five sessions, using the last five-session return."""
from datetime import datetime,time
from zoneinfo import ZoneInfo
NY=ZoneInfo('America/New_York')
def direction(v):return (v>0)-(v<0)
def historical(bars):
    hits=total=0
    for i in range(5,len(bars)-5):
        pred=direction(bars[i][2]-bars[i-5][2])
        outcome=direction(bars[i+5][2]-bars[i][2])
        hits+=pred==outcome
        total+=1
    return hits,total
def track(db,symbol,bars,now):
    days=[b[0] for b in bars]
    for day,issued,signal in db.execute('select day,issued,signal from forecasts where symbol=? and hit is null and expired=0',(symbol,)).fetchall():
        if day not in days:continue
        i=days.index(day)
        if i+1>=len(days):continue
        following=datetime.fromisoformat(days[i+1]).replace(hour=9,minute=30,tzinfo=NY)
        if following.timestamp()<=issued:
            db.execute('update forecasts set expired=1 where symbol=? and day=?',(symbol,day))
        elif i+5<len(days):
            hit=int(signal==direction(bars[i+5][2]-bars[i][2]))
            db.execute('update forecasts set hit=? where symbol=? and day=?',(hit,symbol,day))
    if len(days)>=6:
        day=days[-1]
        age=(datetime.fromtimestamp(now,NY).date()-datetime.fromisoformat(day).date()).days
        close=datetime.fromisoformat(day).replace(hour=16,tzinfo=NY)
        if 0<=age<=4 and close.timestamp()<=now:
            db.execute('insert or ignore into forecasts(symbol,day,issued,signal) values (?,?,?,?)',
                       (symbol,day,now,direction(bars[-1][2]-bars[-6][2])))
    hits,total=historical(bars)
    db.execute('insert or replace into backtests values (?,?,?)',(symbol,hits,total))
