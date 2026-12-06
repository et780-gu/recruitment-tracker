"""Run as python -m scripts.refresh_public_inventory.

Employer feeds (Greenhouse, Lever, Ashby, Workday) are read on every run. Web search,
which finds new employer boards and costs search credits, runs only when
RUN_WEB_SEARCH is not "false" (the workflow turns it on once a day).
"""
import logging
import os

from services import coverage
from services.discovery import refresh_jobs
from services.published_inventory import load, publish
from services.web_discovery import configured, discover, inventory_candidates


def main():
    run_search = os.getenv("RUN_WEB_SEARCH", "true").strip().lower() != "false"
    if configured() and run_search:
        published, _ = load()
        gaps = coverage.report(published)["gaps"]["industries"]
        try:
            discover(industry_gaps=gaps)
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

    published, _ = load()
    rep = coverage.report(published)
    coverage.write(rep)
    coverage.write_companies(coverage.companies(published))
    summary = coverage.markdown(rep)
    print(summary)
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as out:
            out.write(summary)


if __name__ == "__main__":
    main()
