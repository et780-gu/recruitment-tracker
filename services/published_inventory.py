"""Public inventory only; never includes student or application records."""
import json
from pathlib import Path
from datetime import datetime, timezone, timedelta
from services.mba_search import relevant_listing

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
    return rows,data.get("updated_at")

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
