"""Public inventory only; never includes student or application records."""
import json
from pathlib import Path
from datetime import datetime, timezone, timedelta
from services.mba_search import relevant_listing
from services.employer_names import display_employer
import re

PATH=Path(__file__).resolve().parent.parent / "data" / "public_jobs.json"

def load():
    if not PATH.exists():
        return [], None
    data=json.loads(PATH.read_text(encoding="utf-8"))
    rows=[]
    now=datetime.now(timezone.utc)
    for job in data["jobs"]:
        if not isinstance(job,dict) or not relevant_listing(job):
            continue
        checked=datetime.fromisoformat(job["checked"])
        job=dict(job,active=bool(job.get("active")) and timedelta(0)<=now-checked<=timedelta(days=7))
        rows.append(job)
    return without_duplicate_leads(rows),data.get("updated_at")


def _title_key(job, employer):
    title = re.sub(r"\s*@.*$", "", str(job.get("title") or ""))           # "Role @ Employer | Board"
    name = re.escape(employer)
    title = re.sub(r"^\s*" + name + r"\s*[-–—|:]\s*", "", title, flags=re.I)   # "Employer - Role"
    title = re.sub(r"\s*(?:[|–—-]|\bjobs at|\bat)\s+" + name + r"\b.*$", "", title, flags=re.I)  # "Role | Employer", "Role at Employer ..."
    title = re.sub(r"\s*[|–—]\s*" + name + r"\s*$", "", title, flags=re.I)
    return employer.casefold(), re.sub(r"[^a-z0-9]+", " ", title.casefold()).strip()


def without_duplicate_leads(rows):
    """Drop web-search leads that repeat a listing we already read from the employer's own feed."""
    feeds = [j for j in rows if not str(j.get("id", "")).startswith("web:")]
    urls = {str(j.get("url") or "").rstrip("/").lower() for j in feeds}
    keys = {_title_key(j, display_employer(j)) for j in feeds}
    kept = []
    for job in rows:
        if str(job.get("id", "")).startswith("web:"):
            employer = display_employer(job)
            if str(job.get("url") or "").rstrip("/").lower() in urls:
                continue
            if employer != "Not stated" and _title_key(job, employer) in keys:
                continue
        kept.append(job)
    return kept

def publish(jobs, *, refreshed_boards=()):
    PATH.parent.mkdir(parents=True,exist_ok=True)
    previous,_=load()
    by_id = {
        job["id"]: dict(job, active=False) if job.get("board") in refreshed_boards else job
        for job in previous
    }
    for job in jobs:
        if relevant_listing(job):
            by_id[job["id"]]=job
    payload={"updated_at":datetime.now(timezone.utc).isoformat(),"jobs":list(by_id.values())}
    temp=PATH.with_suffix(".tmp")
    temp.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    temp.replace(PATH)
