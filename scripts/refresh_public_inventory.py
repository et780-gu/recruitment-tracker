"""Run as python -m scripts.refresh_public_inventory."""
import logging

from services.discovery import refresh_jobs
from services.published_inventory import publish
from services.web_discovery import configured, discover, inventory_candidates


def main():
    if configured():
        try:
            discover()
        except RuntimeError as exc:
            logging.warning("Web discovery did not complete: %s", exc)
    feeds, sources = refresh_jobs()
    successful = {row["board"]: row["success"] for row in sources if row["success"] and not row["error"]}
    leads = inventory_candidates()
    if not successful and not leads:
        raise RuntimeError("No employer feed or web lead could be refreshed; keeping published inventory.")
    rows = [dict(job, checked=successful[job["board"]]) for job in feeds if job["board"] in successful]
    rows += leads
    publish(rows, refreshed_boards=successful)
    print(f"Processed {len(rows)} candidate/feed records from {len(successful)} successful feeds and web search.")


if __name__ == "__main__":
    main()
