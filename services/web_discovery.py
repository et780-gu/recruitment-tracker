"""Search the public web for job pages, not snippets. Candidates require review."""
import os,json,re,hashlib
from urllib.request import Request,urlopen
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit,urlunsplit
from services.mba_search import FAMILIES, relevant_listing
from datetime import datetime,timezone,timedelta
import threading
_SEARCH_LOCK=threading.Lock()
from storage import db
from concurrent.futures import ThreadPoolExecutor

def configured():
    return bool(os.getenv("TAVILY_API_KEY"))

def canonical(url):
    p=urlsplit(url)
    return urlunsplit((p.scheme.lower(),p.netloc.lower(),p.path.rstrip("/"),p.query,""))

def request_search(query):
    key=(os.getenv("TAVILY_API_KEY") or "").strip()
    if not key:
        raise RuntimeError("Set TAVILY_API_KEY in Streamlit secrets.")
    data=json.dumps(dict(query=query,search_depth="basic",max_results=20,include_raw_content="markdown",include_answer=False,auto_parameters=False,exclude_domains=["linkedin.com","indeed.com","glassdoor.com","ziprecruiter.com","handshake.com","reddit.com","simplify.jobs","jobright.ai","wayup.com"])).encode()
    req=Request("https://api.tavily.com/search",data=data,headers={"Authorization":"Bearer "+key,"Content-Type":"application/json"})
    try:
        with urlopen(req,timeout=30) as res:
            return json.load(res)["results"]
    except HTTPError as exc:
        hints={400:"Invalid request",401:"Invalid or unauthorized API key",403:"Access denied",422:"Invalid request parameters",429:"Rate limit or quota reached",432:"API credits exhausted",433:"Plan limit reached"}
        raise RuntimeError(f"HTTP {exc.code}: {hints.get(exc.code, 'Provider request failed')}") from None
    except URLError:
        raise RuntimeError("Network connection failed") from None

def candidate(row):
    url=row.get("url","")
    p=urlsplit(url)
    if p.scheme!="https" or not p.hostname or p.username or p.password:
        return None
    host=p.hostname.lower()
    if not (host.endswith((".myworkdayjobs.com",".greenhouse.io",".lever.co",".ashbyhq.com",".smartrecruiters.com",".icims.com",".oraclecloud.com",".eightfold.ai")) or re.search(r"(?:^|\.)(?:jobs|careers|career|careersite)\.",host) or re.search(r"/(?:careers?|jobs?|jobdetails|job-detail|job-search|position|recruiting|requisitions|opportunities|vacancies|candidateexperience|jobposting|jobdetail|jobview)(?:/|[.-]|$)",p.path,re.I)):
        return None
    title=(row.get("title") or "").strip()
    raw=row.get("raw_content") or ""
    snippet=row.get("content") or ""
    desc=raw if isinstance(raw,str) and raw.strip() else snippet
    if not isinstance(desc,str) or not desc.strip():
        return None
    # Require a posting-specific title, not a search index or list of jobs.
    if re.search(r"\b(?:search results|job search|all jobs|jobs in united states|open roles|job listings)\b",title,re.I):
        return None
    if re.search(r"\b(?:this (?:job|position|posting) (?:is no longer|has been filled|has expired)|no longer accepting applications|job not found)\b",desc,re.I):
        return None
    location = re.search(r"(?im)^\s*(?:[-*] )?\*{0,2}(?:job )?location\*{0,2}:\*{0,2}[ \t]*([^\n]{2,100})$", desc)
    job=dict(id="web:"+hashlib.sha256(url.encode()).hexdigest()[:24],title=title,company=p.hostname,location=location[1].strip(" *") if location else "Not stated",description=desc[:80000],url=url,source="Web search",sponsorship="Not stated",evidence="Not stated",experience="Not stated",deadline="Not stated")
    if not relevant_listing(job):
        return None
    job["evidence_level"]="Full search extract" if raw else "Search snippet"
    return job

def init(con):
    con.execute("CREATE TABLE IF NOT EXISTS web_candidates (id TEXT PRIMARY KEY, payload TEXT, checked TEXT, review TEXT DEFAULT 'Pending')")
    con.execute("CREATE TABLE IF NOT EXISTS web_search_log (family TEXT PRIMARY KEY, checked TEXT, returned INTEGER, accepted INTEGER, error TEXT)")

def candidates():
    with db() as con:
        init(con)
        return [dict(json.loads(r["payload"]),review=r["review"],checked=r["checked"]) for r in con.execute("SELECT * FROM web_candidates ORDER BY checked DESC")]

def diagnostics():
    with db() as con:
        init(con)
        return [dict(r) for r in con.execute("SELECT * FROM web_search_log ORDER BY family")]

class RefreshDeferred(RuntimeError):
    pass

def discover(industry_gaps=()):
    if not _SEARCH_LOCK.acquire(blocking=False):
        raise RefreshDeferred('A web search is already running.')
    try:
        with db() as con:
            init(con)
            last=con.execute('SELECT MAX(checked) FROM web_search_log WHERE error IS NULL').fetchone()[0]
        if last and datetime.now(timezone.utc)-datetime.fromisoformat(last)<timedelta(hours=24):
            raise RefreshDeferred('Web search is limited to one batch every 24 hours on this app instance.')
        # First validate the API with a single real search; stop immediately on failure.
        first_family, first_config = next(iter(FAMILIES.items()))
        return _discover(first_family, first_config, industry_gaps)
    finally:
        _SEARCH_LOCK.release()

def _discover(first_family, first_config, industry_gaps=()):
    now=datetime.now(timezone.utc).isoformat(timespec="seconds")
    def run(item):
        family,config=item
        degree = ('MBA', 'graduate', 'business')[datetime.now(timezone.utc).toordinal() % 3]
        if config is None:  # an industry that is still below its coverage target
            query=f'Summer 2027 {degree} internship {family} industry employer careers application'
            family="Industry: "+family
        else:
            terms=[x.replace("."," ") for x in config[0].split("|")]
            term=terms[datetime.now(timezone.utc).toordinal()%len(terms)]
            query=f'Summer 2027 {degree} internship {family} {term} employer careers application'
        try:
            rows=request_search(query)
            jobs=[j for j in (candidate(r) for r in rows) if j]
            return family,len(rows),jobs,None
        except Exception as exc:
            return family,0,[],str(exc) if isinstance(exc,RuntimeError) else type(exc).__name__
    first=run((first_family,first_config))
    if first[3]:
        with db() as con:
            init(con)
            con.execute("DELETE FROM web_search_log")
            con.execute("INSERT INTO web_search_log VALUES (?,?,?,?,?)",(first_family,now,0,0,first[3]))
        raise RuntimeError(first[3])
    with ThreadPoolExecutor(max_workers=2) as pool:
        items=[(k,v) for k,v in FAMILIES.items() if k!=first_family]+[(name,None) for name in list(industry_gaps)[:4]]
        results=[first]+list(pool.map(run,items))
    with db() as con:
        init(con)
        for family,count,jobs,error in results:
            con.execute("INSERT OR REPLACE INTO web_search_log VALUES (?,?,?,?,?)",(family,now,count,len(jobs),error))
            for j in jobs:
                con.execute("INSERT INTO web_candidates(id,payload,checked) VALUES (?,?,?) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload,checked=excluded.checked",(j["id"],json.dumps(j),now))
    # Verify discovered public ATS boards independently; never promote search text alone.
    from services.discovery import refresh_discovered_boards
    refresh_discovered_boards([j for _,_,jobs,_ in results for j in jobs])
    return candidates()

def review_candidate(job_id,decision):
    if decision not in ("Approved","Rejected","Pending"):
        raise ValueError("Invalid review")
    with db() as con:
        init(con)
        con.execute("UPDATE web_candidates SET review=? WHERE id=?",(decision,job_id))

def inventory_candidates():
    """Expose screened web leads alongside feeds, without claiming they are open."""
    now=datetime.now(timezone.utc)
    rows=[]
    for job in candidates():
        try:
            checked=datetime.fromisoformat(job["checked"])
            recent=timedelta(0)<=now-checked<=timedelta(days=7)
        except (ValueError,TypeError):
            recent=False
        job["active"]=recent and job.get("review")!="Rejected"
        job["verification"]="Web lead — employer opening status not independently confirmed"
        if job.get("company")=="Verify employer on source":
            job["company"]=urlsplit(job["url"]).hostname or "Not stated"
        rows.append(job)
    return rows
