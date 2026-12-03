"""Public employer feeds, with last successful inventory retained."""
import json, re
from html import unescape
from urllib.request import Request, urlopen
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor
from storage import db
from services.mba_search import eligibility, classify
from services.workday import SITES, fetch as fetch_workday
import threading
_REFRESH_LOCK = threading.Lock()

BOARDS=[("Greenhouse","stripe","Stripe"),("Greenhouse","airbnb","Airbnb"),
("Greenhouse","databricks","Databricks"),("Greenhouse","cloudflare","Cloudflare"),
("Greenhouse","doordashusa","DoorDash"),("Greenhouse","reddit","Reddit"),
("Greenhouse","figma","Figma"),("Greenhouse","mongodb","MongoDB"),
("Greenhouse","lyft","Lyft"),("Greenhouse","affirm","Affirm"),
("Greenhouse","roblox","Roblox"),("Greenhouse","pinterest","Pinterest"),
("Lever","palantir","Palantir"),("Lever","scaleai","Scale AI"),
("Greenhouse","chime","Chime"),("Greenhouse","brex","Brex"),("Greenhouse","ramp","Ramp"),("Greenhouse","robinhood","Robinhood"),("Greenhouse","sofi","SoFi"),("Greenhouse","faire","Faire"),("Greenhouse","warbyparker","Warby Parker"),("Greenhouse","allbirds","Allbirds"),("Greenhouse","sweetgreen","Sweetgreen"),("Greenhouse","oscar","Oscar Health"),("Greenhouse","springhealth","Spring Health"),("Greenhouse","headway","Headway"),("Greenhouse","formlabs","Formlabs"),("Greenhouse","andurilindustries","Anduril"),("Greenhouse","rivian","Rivian"),("Lever","geotab","Geotab")]

def get_json(url):
    with urlopen(Request(url,headers={"User-Agent":"AI-Lab-Internship-Assistant/0.1","Accept":"application/json"}), timeout=12) as response:
        return json.load(response)

def plain(value):
    return re.sub(r"<[^>]+>", " ", unescape(value or "")).strip()

def normalize(provider, slug, company, item):
    title=item.get("title") if provider=="Greenhouse" else item.get("text")
    if not title or not re.search(r"\b(?:interns?|internship|summer\s+associate|summer\s+analyst|co[- ]?op)\b", title, re.I):
        return None
    url=item.get("absolute_url") if provider=="Greenhouse" else item.get("hostedUrl")
    if not item.get("id") or not url or not url.startswith("https://"):
        return None
    location=(item.get("location") or {}).get("name") if provider=="Greenhouse" else (item.get("categories") or {}).get("location")
    desc=plain(item.get("content") if provider=="Greenhouse" else item.get("descriptionPlain") or item.get("description"))
    if provider=="Lever":
        desc += "\n" + "\n".join(plain(x.get("text"))+" "+plain(x.get("content")) for x in item.get("lists",[]))
    job = dict(id=f"{provider.lower()}:{slug}:{item['id']}",company=company,title=title,location=location or "Not stated",sponsorship="Not stated",evidence="Not stated — eligibility screening not yet connected.",experience="Not stated",deadline="Not stated",description=desc,url=url,source=provider)
    job["mba_eligibility"] = eligibility(job)
    job["career_families"] = classify(job)
    return job

def fetch_board(board):
    provider,slug,company=board
    if provider=="Greenhouse":
        rows=get_json(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true")["jobs"]
    else:
        rows=[]
        for offset in range(0,10000,100):
            page=get_json(f"https://api.lever.co/v0/postings/{slug}?mode=json&skip={offset}&limit=100")
            if not isinstance(page,list):
                raise ValueError("Invalid Lever response")
            rows.extend(page)
            if len(page)<100:
                break
        else:
            raise ValueError("Pagination limit reached")
    if not isinstance(rows,list):
        raise ValueError("Invalid job list")
    return list({j["id"]:j for j in (normalize(provider,slug,company,r) for r in rows) if j}.values())

def init(con):
    con.execute("CREATE TABLE IF NOT EXISTS inventory (id TEXT PRIMARY KEY, board TEXT, payload TEXT, active INTEGER)")
    con.execute("CREATE TABLE IF NOT EXISTS inventory_sources (board TEXT PRIMARY KEY, checked TEXT, success TEXT, error TEXT)")

def snapshot():
    with db() as con:
        init(con)
        jobs=[dict(json.loads(r["payload"]),active=bool(r["active"])) for r in con.execute("SELECT payload,active FROM inventory")]
        sources=[dict(r) for r in con.execute("SELECT * FROM inventory_sources ORDER BY board")]
    return jobs,sources

def refresh_jobs():
    if not _REFRESH_LOCK.acquire(blocking=False):
        return snapshot()
    try:
        return _refresh_jobs()
    finally:
        _REFRESH_LOCK.release()

def _refresh_jobs():
    _, previous = snapshot()
    known = {r["board"]:r for r in previous}
    def key_for(board):
        return board[0]+":"+board[1]+(":"+board[3] if board[0]=="Workday" else "")
    # Retry previously working sources and new configurations; failed-only endpoints are paused.
    with db() as con:
        con.execute("CREATE TABLE IF NOT EXISTS discovered_boards (board TEXT PRIMARY KEY, config TEXT)")
        dynamic=[tuple(json.loads(r["config"])) for r in con.execute("SELECT config FROM discovered_boards")]
    configs={key_for(b):b for b in dynamic+BOARDS+[("Workday",)+site for site in SITES]}
    boards = [b for key,b in configs.items() if key in known and known[key]["success"] and not known[key]["error"]]
    # New boards are discovered from actual search hits, never speculative endpoints.
    def run(board):
        key=board[0]+":"+board[1]+(":"+board[3] if board[0]=="Workday" else "")
        now=datetime.now(timezone.utc).isoformat(timespec="seconds")
        try:
            return key,now,(fetch_workday(tuple(board[1:]), plain) if board[0]=="Workday" else fetch_board(board)),None
        except Exception as exc:
            return key,now,None,type(exc).__name__+": "+str(exc)[:200]
    with ThreadPoolExecutor(max_workers=12) as pool:
        results=list(pool.map(run, boards))
    with db() as con:
        init(con)
        for key,now,jobs,error in results:
            if error:
                con.execute("INSERT INTO inventory_sources VALUES (?,?,NULL,?) ON CONFLICT(board) DO UPDATE SET checked=excluded.checked,error=excluded.error",(key,now,error))
                continue
            con.execute("UPDATE inventory SET active=0 WHERE board=?",(key,))
            for j in jobs:
                con.execute("INSERT INTO inventory VALUES (?,?,?,1) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload,active=1",(j["id"],key,json.dumps(j)))
            con.execute("INSERT INTO inventory_sources VALUES (?,?,?,NULL) ON CONFLICT(board) DO UPDATE SET checked=excluded.checked,success=excluded.success,error=NULL",(key,now,now))
    return snapshot()


def refresh_discovered_boards(candidates):
    """Discover new board slugs from search hits, then use the public feed itself."""
    from urllib.parse import urlsplit
    boards={}
    for job in candidates:
        p=urlsplit(job["url"])
        parts=p.path.strip("/").split("/")
        if not parts or not re.fullmatch(r"[A-Za-z0-9_-]+",parts[0]):
            continue
        slug=parts[0]
        if p.hostname in ("boards.greenhouse.io","job-boards.greenhouse.io") and len(parts)>2 and parts[1]=="jobs":
            provider="Greenhouse"
        elif p.hostname in ("jobs.lever.co",) and len(parts)>1:
            provider="Lever"
        else:
            continue
        key=provider+":"+slug
        boards[key]=(provider,slug,slug)
    known={b[0]+":"+b[1]:b for b in BOARDS}
    selected=[(key,known.get(key,board)) for key,board in boards.items()][:20]
    def run(entry):
        key,board=entry
        try:
            return key,fetch_board(board),None
        except Exception as exc:
            return key,None,type(exc).__name__
    with ThreadPoolExecutor(max_workers=6) as pool:
        results=list(pool.map(run,selected))
    now=datetime.now(timezone.utc).isoformat(timespec="seconds")
    with db() as con:
        init(con)
        con.execute("CREATE TABLE IF NOT EXISTS discovered_boards (board TEXT PRIMARY KEY, config TEXT)")
        for key,rows,error in results:
            if error:
                con.execute("INSERT INTO inventory_sources VALUES (?,?,NULL,?) ON CONFLICT(board) DO UPDATE SET checked=excluded.checked,error=excluded.error",(key,now,error))
                continue
            con.execute("INSERT OR IGNORE INTO discovered_boards VALUES (?,?)",(key,json.dumps(boards[key])))
            con.execute("UPDATE inventory SET active=0 WHERE board=?",(key,))
            for j in rows:
                con.execute("INSERT INTO inventory VALUES (?,?,?,1) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload,active=1",(j["id"],key,json.dumps(j)))
            con.execute("INSERT INTO inventory_sources VALUES (?,?,?,NULL) ON CONFLICT(board) DO UPDATE SET checked=excluded.checked,success=excluded.success,error=NULL",(key,now,now))
