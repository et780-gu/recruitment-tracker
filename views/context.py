"""Shared per-run state: the demo student, their profile and goals, the public index and ranking.

Only immutable public data is cached across sessions. Student records are read per run.
"""
import json
import logging
from types import SimpleNamespace

import streamlit as st

from demo_data import ALUMNI, JOBS as DEMO_JOBS
from services.discovery import snapshot
from services.employer_names import display_employer
from services.plan import DEFAULT_GOALS, rank, week_key
from services.published_inventory import PATH as INVENTORY_PATH, load as load_published
from services.search_index import build_index, career_matches
from services.web_discovery import inventory_candidates
from storage import applications, contacts, get_profile

logger = logging.getLogger(__name__)
STUDENTS = ["Demo student A", "Demo student B", "Demo student C"]


@st.cache_resource(ttl=300, max_entries=3, show_spinner=False)
def public_index(version):
    published, published_at = load_published()
    jobs, metadata = build_index(published)
    return published, published_at, jobs, metadata


@st.cache_resource(ttl=300, max_entries=8, show_spinner=False)
def indexed_career_matches(version, active_ids, interests, _jobs):
    return career_matches(_jobs, interests)


def inventory_version():
    try:
        stat = INVENTORY_PATH.stat()
        return (stat.st_mtime_ns, stat.st_size)
    except FileNotFoundError:
        return (0, 0)


def build():
    """Collect everything a page needs for this run and store it in session state."""
    student = st.session_state.get("demo_persona", STUDENTS[0])
    version = inventory_version()
    try:
        published, published_at, jobs, metadata = public_index(version)
    except Exception:
        logger.exception("Unable to load published inventory")
        published, published_at, jobs, metadata = [], None, [], {}

    profile = get_profile(student)
    goals = dict(DEFAULT_GOALS, **((profile or {}).get("goals") or {}))
    resumes = st.session_state.setdefault("resumes", {})
    personal = resumes.setdefault(student, {})
    active = st.session_state.setdefault("active_resumes", {})
    active_name = active.get(student)
    active_skills = personal[active_name]["skills"] if active_name in personal else None

    # Ranking depends on goals and the active résumé; cache it per student for this session.
    key = json.dumps([version, student, goals, sorted(active_skills) if active_skills is not None else None], sort_keys=True)
    cache = st.session_state.setdefault("_ranked", {})
    if cache.get(student, (None,))[0] != key:
        cache[student] = (key, rank(jobs, metadata, goals, active_skills))
    ranked = cache[student][1]

    alumni_by_employer = {}
    for person in ALUMNI:
        alumni_by_employer.setdefault(person["company"].casefold(), []).append(person)

    ctx = SimpleNamespace(
        student=student, version=version, published=published, published_at=published_at,
        jobs=jobs, metadata=metadata, profile=profile, goals=goals, personal=personal,
        active_resumes=active, active_name=active_name, active_skills=active_skills,
        ranked=ranked, saved=applications(student), contacts=contacts(student),
        alumni_by_employer=alumni_by_employer, week=week_key(),
    )
    st.session_state["ctx"] = ctx
    return ctx


def ctx():
    return st.session_state["ctx"]


def go(name):
    st.switch_page(st.session_state["pages"][name])


def weekly_roles(c=None):
    c = c or ctx()
    return c.ranked[: c.goals["roles"]]


def legacy_jobs(c=None):
    """Published jobs plus older snapshots, so saved applications keep rendering after a refresh."""
    c = c or ctx()
    if not c.saved:
        return list(c.published)
    old_jobs, _ = snapshot()
    combined = {j["id"]: j for j in old_jobs + inventory_candidates()}
    for job in c.published:
        old = combined.get(job["id"])
        if not old or job.get("checked", "") >= old.get("checked", ""):
            combined[job["id"]] = job
    return DEMO_JOBS + list(combined.values())


def suggested_people(c=None, limit=None):
    """Fictional alumni at employers of this week's roles first, then everyone else."""
    c = c or ctx()
    employers = [display_employer(job).casefold() for job, _, _ in weekly_roles(c)]
    people, seen = [], set()
    for employer in employers:
        for person in c.alumni_by_employer.get(employer, ()):
            if person["name"] not in seen:
                seen.add(person["name"])
                people.append(person)
    for person in ALUMNI:
        if person["name"] not in seen:
            seen.add(person["name"])
            people.append(person)
    return people[:limit] if limit else people


def stage_of(name, c=None):
    c = c or ctx()
    return c.contacts.get(name, {}).get("stage", "suggested")


def pipeline(c=None):
    """People in the outreach pipeline: anyone with a saved stage, plus this week's suggestions."""
    c = c or ctx()
    names = set(c.contacts)
    count = max(c.goals["chats"] * 2, 3)
    picks = [p for p in suggested_people(c) if p["name"] in names]
    picks += [p for p in suggested_people(c) if p["name"] not in names][: max(count - len(picks), 0)]
    return picks


def first_name(c=None):
    c = c or ctx()
    return ((c.profile or {}).get("name") or c.student).split()[0]
