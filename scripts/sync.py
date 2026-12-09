"""Read-only import of the 2026/27 Sunday league; refuses incomplete snapshots."""
import argparse, json, re, collections
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from bs4 import BeautifulSoup
from urllib.robotparser import RobotFileParser

ROOT=Path(__file__).resolve().parents[1]
BASE="https://www.hometeamsonline.com/teams/default.asp"
SOURCE=BASE+"?d=ALL&format=List&p=schedule&s=hockey&u=TEENRANCHHOCKEYLEAGU"
STANDINGS=BASE+"?p=standings&s=hockey&u=TEENRANCHHOCKEYLEAGU"
AGENT="SundayHockeyCompanion/1.0"
SPLIT="2026-12-06"
TEAMS={name:d for d,names in {
"A":["Kings","St. Pats","Drunken Ducks","Bearcats","Tin Cans","Danglin' Ducks"],
"B":["Shockers","Chiefs","Superlube","Ice Buckets","Spartans","Greasy Kings"],
"C":["Wooden Skates","Dad Bods","Jets","Rockets","Zambroskies","Island Lake Sharks"]
}.items() for name in names}
def clean(s):
    return " ".join(s.replace("’","'").split())
def get(url):
    with urlopen(Request(url,headers={"User-Agent":AGENT}),timeout=30) as r:
        return r.read().decode(r.headers.get_content_charset() or "utf-8",errors="replace")
def check_robots():
    rp=RobotFileParser()
    try:
        rp.parse(get("https://www.hometeamsonline.com/robots.txt").splitlines())
    except Exception as exc:
        if getattr(exc,"code",None)==404: return
        raise RuntimeError("Could not verify robots.txt; stopping") from exc
    if not all(rp.can_fetch(AGENT,u) for u in (SOURCE,STANDINGS)):
        raise RuntimeError("Source robots.txt disallows this retrieval")
def rows(html):
    for tr in BeautifulSoup(html,"html.parser").find_all("tr"):
        cells=tr.find_all(["td","th"],recursive=False)
        if not cells or tr.find("tr"): continue
        yield [clean(c.get_text(" ",strip=True)) for c in cells]
def score(s):
    if not s: return None
    m=re.fullmatch(r"(\d+)\s*(?:[WLT])?",s,re.I)
    if not m: raise ValueError("Unrecognized score: "+s)
    return int(m.group(1))
def parse_schedule(html):
    date=None
    games=[]
    for cells in rows(html):
        line=" ".join(cells)
        m=re.search(r"(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),\s+[A-Za-z]+\s+\d{1,2},\s+\d{4}",line)
        if m:
            date=datetime.strptime(m.group(),"%A, %B %d, %Y").date()
            continue
        if not date or date.weekday()!=6 or len(cells)<7: continue
        tm=re.fullmatch(r"\d{1,2}:\d{2}\s*[ap]m",cells[0],re.I)
        if not tm or cells[3].lower() not in ("vs.","vs","v."): continue
        h,a=cells[1],cells[4]
        if h not in TEAMS or a not in TEAMS or h==a:
            raise ValueError("Unexpected Sunday team: "+str(cells))
        hs,away=score(cells[2]),score(cells[5])
        if (hs is None)!=(away is None): raise ValueError("Partial score")
        t=datetime.strptime(cells[0].upper().replace(" ",""),"%I:%M%p")
        games.append(dict(date=date.isoformat(),time=t.strftime("%I:%M %p").lstrip("0"),home=h,away=a,hs=hs,**{"as":away},location=cells[6]))
    games.sort(key=lambda g:(g["date"],datetime.strptime(g["time"],"%I:%M %p")))
    return games
def parse_standings(html):
    out={}
    for cells in rows(html):
        if len(cells)<8 or cells[0] not in TEAMS or cells[0] in out: continue
        if not re.fullmatch(r"\d+-\d+(?:-\d+)?",cells[1]): continue
        w,l,*t=map(int,cells[1].split("-"))
        out[cells[0]]=[w,l,t[0] if t else 0,int(cells[5]),int(cells[6]),int(cells[7])]
    return out
def validate(games,official,previous=None):
    if len(games)<200 or len({g["date"] for g in games})<23:
        raise ValueError("Full-season schedule missing or incomplete: "+str(len(games)))
    if set(official)!=set(TEAMS): raise ValueError("Missing official standings teams")
    totals={t:[0]*6 for t in TEAMS}
    slots=set()
    for g in games:
        k=(g["date"],g["time"])
        if k in slots: raise ValueError("Duplicate slot "+str(k))
        slots.add(k)
        if not "2026-09-01"<=g["date"]<="2027-05-31": raise ValueError("Unexpected season")
        if g["date"]>=SPLIT or g["hs"] is None: continue
        for t,s,o in [(g["home"],g["hs"],g["as"]),(g["away"],g["as"],g["hs"])]:
            r=totals[t];r[0]+=s>o;r[1]+=s<o;r[2]+=s==o;r[3]+=2 if s>o else int(s==o);r[4]+=s;r[5]+=o
    if totals!=official: raise ValueError("Pre-division scores do not reconcile to official standings: "+str({t:(totals[t],official[t]) for t in TEAMS if totals[t]!=official[t]}))
    if previous:
        old={(g["date"],g["home"],g["away"]) for g in previous["games"] if g["hs"] is not None}
        new={(g["date"],g["home"],g["away"]) for g in games if g["hs"] is not None}
        if not old<=new: raise ValueError("Previously published scores disappeared; review required")
def main():
    p=argparse.ArgumentParser();p.add_argument("--write",action="store_true");args=p.parse_args()
    check_robots()
    games=parse_schedule(get(SOURCE));official=parse_standings(get(STANDINGS))
    dest=ROOT/"site"/"league.json"
    previous=json.loads(dest.read_text()) if dest.exists() else None
    validate(games,official,previous)
    data=dict(season="2026/27",split=SPLIT,teams=TEAMS,games=games,source=SOURCE)
    print(f"Validated {len(games)} games; {sum(g['hs'] is not None for g in games)} final; all 18 regular-season records reconcile.")
    if args.write:
        if previous and all(previous.get(k)==v for k,v in data.items()):
            print("No data changes");return
        data["updated"]=datetime.now(timezone.utc).isoformat()
        dest.write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
if __name__=="__main__": main()
