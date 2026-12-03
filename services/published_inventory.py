"""Public inventory only; never includes student or application records."""
import json
from pathlib import Path
from datetime import datetime, timezone, timedelta
from services.mba_search import masters_eligibility

PATH=Path(__file__).resolve().parent.parent / "data" / "public_jobs.json"

def load():
    if not PATH.exists():
        return [], None
    data=json.loads(PATH.read_text(encoding="utf-8"))
    rows=[]
    now=datetime.now(timezone.utc)
    for job in data["jobs"]:
        if not isinstance(job,dict) or not masters_eligibility(job):
            continue
        checked=datetime.fromisoformat(job["checked"])
        job=dict(job,active=bool(job.get("active")) and timedelta(0)<=now-checked<=timedelta(days=7))
        rows.append(job)
    return rows,data.get("updated_at")

def publish(jobs):
    PATH.parent.mkdir(parents=True,exist_ok=True)
    previous,_=load()
    by_id={j["id"]:j for j in previous}
    for job in jobs:
        if masters_eligibility(job):
            by_id[job["id"]]=job
    payload={"updated_at":datetime.now(timezone.utc).isoformat(),"jobs":list(by_id.values())}
    temp=PATH.with_suffix(".tmp")
    temp.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    temp.replace(PATH)
