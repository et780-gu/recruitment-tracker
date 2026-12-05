"""Public employer feeds, with last successful inventory retained."""
import json, re
from html import unescape
from urllib.request import Request, urlopen
from datetime import datetime, timezone
from pathlib import Path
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

# Boards found by web discovery, kept in the repo so each scheduled run builds on the last one.
SAVED_BOARDS = Path(__file__).resolve().parent.parent / "data" / "job_boards.json"
PROVIDERS = ("Greenhouse", "Lever", "Ashby")

def saved_boards():
    try:
        rows = json.loads(SAVED_BOARDS.read_text(encoding="utf-8")).get("boards", [])
    except (OSError, ValueError):
        return []
    return [tuple(r) for r in rows if isinstance(r, list) and len(r) == 3 and r[0] in PROVIDERS and re.fullmatch(r"[A-Za-z0-9_.-]+", str(r[1]))]

def save_boards(new):
    rows = {b[0] + ":" + b[1]: list(b) for b in saved_boards()}
    known = {b[0] + ":" + b[1] for b in BOARDS}
    for b in new:
        key = b[0] + ":" + b[1]
        if key not in known:
            rows.setdefault(key, list(b))
    SAVED_BOARDS.parent.mkdir(parents=True, exist_ok=True)
    payload = {"note": "Public employer job boards found by web discovery. Only the boards' own public feeds are read.",
               "boards": sorted(rows.values())}
    SAVED_BOARDS.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

def get_json(url):
    with urlopen(Request(url,headers={"User-Agent":"AI-Lab-Internship-Assistant/0.1","Accept":"application/json"}), timeout=12) as response:
        return json.load(response)

def plain(value):
    return re.sub(r"<[^>]+>", " ", unescape(value or "")).strip()

def normalize(provider, slug, company, item):
    if provider=="Ashby" and item.get("isListed") is False:
        return None
    title=item.get("text") if provider=="Lever" else item.get("title")
    if not title or not re.search(r"\b(?:interns?|internship|summer\s+associate|summer\s+analyst|co[- ]?op)\b", title, re.I):
        return None
    url={"Greenhouse":item.get("absolute_url"),"Lever":item.get("hostedUrl"),"Ashby":item.get("jobUrl")}.get(provider)
    if not item.get("id") or not url or not url.startswith("https://"):
        return None
    if provider=="Greenhouse":
        location=(item.get("location") or {}).get("name")
    elif provider=="Lever":
        location=(item.get("categories") or {}).get("location")
    else:
        location=item.get("location") if isinstance(item.get("location"),str) else None
    desc=plain(item.get("content") if provider=="Greenhouse" else item.get("descriptionPlain") or item.get("description") or item.get("descriptionHtml"))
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
    elif provider=="Ashby":
        rows=get_json(f"https://api.ashbyhq.com/posting-api/job-board/{slug}")["jobs"]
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
        jobs=[dict(json.loads(r["payload"]), active=bool(r["active"]), board=r["board"]) for r in con.execute("SELECT payload,active,board FROM inventory")]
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
    def key_for(board):
        return board[0]+":"+board[1]+(":"+board[3] if board[0]=="Workday" else "")
    # Retry failed feeds on subsequent scheduled refreshes.
    with db() as con:
        con.execute("CREATE TABLE IF NOT EXISTS discovered_boards (board TEXT PRIMARY KEY, config TEXT)")
        dynamic=[tuple(json.loads(r["config"])) for r in con.execute("SELECT config FROM discovered_boards")]
    configs={key_for(b):b for b in dynamic+saved_boards()+BOARDS+[("Workday",)+site for site in SITES]}
    boards = list(configs.values())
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
        elif p.hostname=="jobs.ashbyhq.com" and len(parts)>1:
            provider="Ashby"
        else:
            continue
        key=provider+":"+slug
        boards[key]=(provider,slug,re.sub(r"[-_]+"," ",slug).title())
    known={b[0]+":"+b[1]:b for b in BOARDS+saved_boards()}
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
    save_boards([boards[key] for key,rows,error in results if not error])
