"""Shared per-run state: the signed-in student, their profile and goals, the public index and ranking.

Only immutable public data is cached across sessions. Student records are read per run.
"""
import json
import logging
from datetime import date
from types import SimpleNamespace

import streamlit as st

from demo_data import JOBS as DEMO_JOBS
from services import alumni as alumni_source
from services.discovery import snapshot
from services.employer_names import display_employer
from services.plan import DEFAULT_GOALS, interests_for, rank, week_key
from services.published_inventory import PATH as INVENTORY_PATH, load as load_published
from services.search_index import build_index, career_matches
from services.web_discovery import inventory_candidates
from storage import applications, contacts, get_profile, session_user, student_id, user_email

logger = logging.getLogger(__name__)
SIGNED_IN = {"dashboard", "jobs", "people", "resume", "tracker", "settings", "upload", "goals", "plan"}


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


def current_user():
    """The signed-in user id, restored from the sign-in token in the address bar after a reload."""
    if st.session_state.get("uid"):
        return st.session_state["uid"]
    token = st.query_params.get("s")
    uid = session_user(token)
    if uid:
        st.session_state["uid"], st.session_state["token"] = uid, token
    return uid


def sign_in(uid, token):
    st.session_state["uid"], st.session_state["token"] = uid, token
    st.session_state.pop("_ranked", None)


def sign_out():
    for key in ("uid", "token", "_ranked", "ctx"):
        st.session_state.pop(key, None)
    st.query_params.clear()


def goals_of(profile):
    goals = dict(DEFAULT_GOALS, **((profile or {}).get("goals") or {}))
    if goals.get("functions"):
        goals["interests"] = interests_for(goals["functions"])
    return goals


@st.cache_data(ttl=900, show_spinner=False)
def _alumni():
    """Real alumni from the private sheet when its secrets are set; re-read every 15 minutes."""
    try:
        secrets = {k: st.secrets[k] for k in ("alumni_sheet", "gcp_service_account") if k in st.secrets}
    except Exception:  # no secrets file at all (local runs, tests)
        secrets = {}
    return alumni_source.load(secrets)


def build(progress=None):
    """Collect everything a page needs for this run and store it in session state.
    progress(pct, stage, label, detail) is called as each stage starts; progress.activate(), when present,
    marks this run as real work so the loading screen shows (see views/loading.py)."""
    progress = progress or (lambda *a, **k: None)
    activate = getattr(progress, "activate", lambda: None)
    progress(6, 0, "Opening today's listings")
    uid = current_user()
    student = student_id(uid) if uid else None
    version = inventory_version()
    if st.session_state.get("_inventory_version") != version:  # new listings to load
        activate()
        st.session_state["_inventory_version"] = version
    try:
        published, published_at, jobs, metadata = public_index(version)
    except Exception:
        logger.exception("Unable to load published inventory")
        published, published_at, jobs, metadata = [], None, [], {}

    progress(28, 1, "Reading your profile" if student else "Getting the list ready",
             f"{len(jobs)} open listings loaded")
    profile = (get_profile(student) if student else None) or {}
    goals = goals_of(profile)
    resume = profile.get("resume") or {}
    active_skills = set(resume.get("skills") or []) if resume else None

    # Ranking depends on goals and the resume; cache it per student for this session.
    key = json.dumps([version, student, goals, sorted(active_skills) if active_skills is not None else None], sort_keys=True)
    cache = st.session_state.setdefault("_ranked", {})
    if cache.get(student, (None,))[0] != key:
        activate()
        progress(40, 2, "Ranking roles against your goals" if student else "Sorting roles",
                 f"Scoring {len(jobs)} listings" + (" on your resume and targets" if student else ""))
        cache[student] = (key, rank(jobs, metadata, goals, active_skills))
    ranked = cache[student][1]

    progress(72, 3, "Finding alumni at these employers")
    alumni, alumni_kind = _alumni()
    alumni_by_employer = {}
    for person in alumni:
        alumni_by_employer.setdefault(person["company"].casefold(), []).append(person)

    ctx = SimpleNamespace(
        uid=uid, student=student, email=user_email(uid) if uid else None, version=version, published=published,
        published_at=published_at, jobs=jobs, metadata=metadata, profile=profile, goals=goals, resume=resume,
        active_skills=active_skills, ranked=ranked, saved=applications(student) if student else {},
        contacts=contacts(student) if student else {}, alumni=alumni, alumni_real=alumni_kind == "sheet",
        alumni_note="From LinkedIn, read-only" if alumni_kind == "sheet" else "Fictional records", alumni_by_employer=alumni_by_employer, week=week_key(),
    )
    st.session_state["ctx"] = ctx
    return ctx


def ctx():
    return st.session_state["ctx"]


def go(name, **params):
    token = st.session_state.get("token")
    query = dict(params, **({"s": token} if token else {}))
    st.switch_page(st.session_state["pages"][name], query_params=query or None)


def weekly_roles(c=None):
    c = c or ctx()
    # Listings that name their employer come first; unnamed web leads stay in All roles.
    named = [row for row in c.ranked if display_employer(row[0]) != "Not stated"]
    unnamed = [row for row in c.ranked if display_employer(row[0]) == "Not stated"]
    return (named + unnamed)[: c.goals["roles"]]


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
    """Alumni at employers of this week's roles first, then everyone else."""
    c = c or ctx()
    employers = [display_employer(job).casefold() for job, _, _ in weekly_roles(c)]
    people, seen = [], set()
    for employer in employers:
        for person in c.alumni_by_employer.get(employer, ()):
            if person["name"] not in seen:
                seen.add(person["name"])
                people.append(person)
    for person in c.alumni:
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
    return ((c.profile or {}).get("name") or "there").split()[0]


def initials(c=None):
    c = c or ctx()
    name = (c.profile or {}).get("name") or c.email or "?"
    return "".join(part[0] for part in name.split()[:2]).upper()


def week_label(c=None):
    c = c or ctx()
    monday = date.fromisoformat(c.week)
    return f"Week of {monday:%b} {monday.day}"
