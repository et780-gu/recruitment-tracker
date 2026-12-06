"""How well the published inventory covers the team's collection targets.

Targets: at least 30 active internship listings for every role category and every
industry the app offers (services.plan.FUNCTIONS and INDUSTRIES). The report is
written to data/coverage.json and also steers web discovery toward thin areas.
"""
import json
from datetime import datetime, timezone
from pathlib import Path

from services.mba_search import classify
from services.plan import FUNCTIONS, INDUSTRIES, industry_match

TARGET = 30
PATH = Path(__file__).resolve().parent.parent / "data" / "coverage.json"


def report(jobs, target=TARGET):
    active = [job for job in jobs if job.get("active", True)]
    roles = dict.fromkeys(FUNCTIONS, 0)
    industries = dict.fromkeys(INDUSTRIES, 0)
    for job in active:
        families = set(job.get("career_families") or classify(job))
        for name, members in FUNCTIONS.items():
            if families & set(members):
                roles[name] += 1
        for name in industry_match(job, INDUSTRIES):
            industries[name] += 1
    return {
        "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "target": target,
        "active_listings": len(active),
        "roles": roles,
        "industries": industries,
        "gaps": {
            "roles": sorted((n for n, c in roles.items() if c < target), key=roles.get),
            "industries": sorted((n for n, c in industries.items() if c < target), key=industries.get),
        },
    }


COMPANIES = PATH.with_name("companies.json")


def companies(jobs):
    """Employers with active listings, by display name, most listings first (the alumni collector's work list)."""
    from collections import Counter
    from services.employer_names import display_employer
    counts = Counter(display_employer(job) for job in jobs if job.get("active", True))
    counts.pop("Not stated", None)
    return [{"company": name, "open_listings": n} for name, n in counts.most_common()]


def write_companies(rows):
    COMPANIES.write_text(json.dumps({"note": "Employers with active listings, most first. Used by the alumni collector.",
                                     "companies": rows}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write(rep):
    PATH.parent.mkdir(parents=True, exist_ok=True)
    PATH.write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")


def markdown(rep):
    """Short table for the GitHub Actions run summary."""
    t = rep["target"]
    lines = [f"### Internship coverage (target {t} active listings each)", "",
             f"{rep['active_listings']} active listings in total.", "",
             "| Group | Category | Listings | Status |", "|---|---|---:|---|"]
    for group, key in (("Role", "roles"), ("Industry", "industries")):
        for name, count in rep[key].items():
            lines.append(f"| {group} | {name} | {count} | {'Met' if count >= t else f'{t - count} to go'} |")
    return "\n".join(lines) + "\n"
