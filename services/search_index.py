"""Build a read-only index of public posting data. No user records are cached."""
from services.mba_search import eligibility, classify, explore
from services.job_filters import geography, posting_details
from services.web_discovery import canonical
from services.employer_names import display_employer

def build_index(published):
    unique = {}
    for job in published:
        if job["active"] and eligibility(job):
            url = canonical(job["url"])
            if url not in unique or (unique[url].get("verification") and not job.get("verification")):
                unique[url] = job
    jobs = list(unique.values())
    metadata = {}
    for job in jobs:
        categories = classify(job)
        metadata[job["id"]] = {
            "categories": categories,
            "searchable": " ".join([job["title"], display_employer(job), job["company"], job["location"], job["description"], *categories]).lower(),
            "places": geography(job),
            "details": posting_details(job),
        }
    return jobs, metadata

def career_matches(jobs, interests):
    return {job["id"]: explore(job, interests) for job in jobs}
