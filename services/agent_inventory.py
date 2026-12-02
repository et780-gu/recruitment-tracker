"""Read the shared public inventory without modifying application state."""
import json
import hashlib
from pathlib import Path
from datetime import datetime, timezone, timedelta
from urllib.parse import urlsplit, urlunsplit
from services.mba_search import eligibility

PATH = Path(__file__).resolve().parent.parent / "jobs.json"

def canonical(url):
    p = urlsplit(url)
    return urlunsplit((p.scheme.lower(), p.netloc.lower(), p.path.rstrip("/"), p.query, ""))

def load_inventory(path=PATH):
    try:
        data=json.loads(path.read_text(encoding="utf-8"))
        rows=data["jobs"]
        if not isinstance(rows,list):
            raise ValueError("Invalid inventory")
    except (OSError, ValueError, KeyError, TypeError):
        return [], None, "Agent inventory unavailable or invalid."
    jobs=[]
    seen=set()
    now=datetime.now(timezone.utc)
    for row in rows:
        try:
            if not isinstance(row,dict):
                continue
            j={k:row[k] for k in ("title","company","location","url","description","mba_evidence","term_evidence","verified_at")}
            if any(not isinstance(v,str) or not v.strip() for v in j.values()):
                continue
            p=urlsplit(j["url"])
            if p.scheme!="https" or not p.hostname or p.username or p.password:
                continue
            if j["mba_evidence"] not in j["title"]+"\n"+j["description"] or j["term_evidence"] not in j["title"]+"\n"+j["description"]:
                continue
            if not eligibility(j):
                continue
            checked=datetime.fromisoformat(j["verified_at"].replace("Z","+00:00"))
            key=canonical(j["url"])
            if key in seen:
                continue
            seen.add(key)
            active=row.get("active") is True and timedelta(0)<=now-checked<=timedelta(days=7)
            j.update(id="agent:"+hashlib.sha256(key.encode()).hexdigest()[:24],active=active,source="Agent search",sponsorship="Not stated",evidence="Not stated",experience="Not stated",deadline="Not stated")
            jobs.append(j)
        except (ValueError,TypeError,KeyError):
            continue
    return jobs,data.get("updated_at"),None
