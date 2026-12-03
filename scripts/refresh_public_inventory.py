"""Run as python -m scripts.refresh_public_inventory."""
from services.web_discovery import discover, inventory_candidates, configured
from services.published_inventory import publish
from services.discovery import snapshot
from datetime import datetime, timezone

def main():
    if not configured():
        raise RuntimeError("Missing TAVILY_API_KEY")
    discover()
    feeds,sources=snapshot()
    successful={r["board"]:r["success"] for r in sources if r["success"] and not r["error"]}
    # Direct feeds discovered in this run are supplementary; search leads retain their warning.
    checked=datetime.now(timezone.utc).isoformat()
    rows=[dict(j,checked=checked) for j in feeds if j.get("active")]
    rows+=inventory_candidates()
    publish(rows)
    print(f"Published {len(rows)} candidate/feed records; {len(successful)} successful feeds.")

if __name__=="__main__":
    main()
