"""Small helpers shared by the design screens."""
import re
from html import escape

from services.employer_names import display_employer
from services.presentation import _logo_data
from storage import save_profile
from views.context import weekly_roles

FIT_COLORS = {"Strong fit": ("#DCE3FF", "#1A34C8"), "Good fit": ("#F1EFEA", "#4A4E58"),
              "Possible fit": ("#F1EFEA", "#4A4E58"), "Stretch": ("#FBEBDD", "#8A4A12")}


def logo_html(company, size=26):
    """Inside a designed tile: the employer's logo when we have one, otherwise its first letter."""
    slug = re.sub(r"[^a-z0-9]+", "-", (company or "").lower()).strip("-")
    data = _logo_data(slug) if company and company != "Not stated" else None
    if data:
        return (f'<img src="data:image/png;base64,{data}" alt="{escape(company, quote=True)}" '
                f'style="width: {size}px; height: {size}px; object-fit: contain">')
    return escape((company or "?")[:1].upper() if company != "Not stated" else "?")


def alumni_label(c, company):
    n = len(c.alumni_by_employer.get((company or "").casefold(), ()))
    return f"{n} alum{'ni' if n != 1 else ''}" if n else ""


def school_of(c):
    return (c.profile or {}).get("school") or "my school"


def student_focus(c):
    short = {"Strategy and BizOps": "strategy", "Investing and VC": "investing", "Product management": "product management",
             "Finance and corp dev": "finance", "Operations": "operations", "Marketing": "marketing", "Data and analytics": "analytics"}
    functions = [short.get(f, f.lower()) for f in (c.goals.get("functions") or [])]
    focus = " and ".join(functions[:2]) if functions else "MBA"
    goal = "internships" if (c.profile or {}).get("goal", "internship") == "internship" else "full-time roles"
    return focus, goal


def job_by_id(c, job_id):
    return next((job for job in c.jobs if job["id"] == job_id), None)


def polish_target(c):
    """The role the polisher works on: the one picked last, else the first saved role, else this week's top role."""
    import streamlit as st
    chosen = job_by_id(c, st.session_state.get("polish_job")) if st.session_state.get("polish_job") else None
    if chosen:
        return chosen
    for job_id in c.saved:
        job = job_by_id(c, job_id)
        if job and job.get("description", "").strip():
            return job
    roles = weekly_roles(c)
    return roles[0][0] if roles else None


def mark_reviewed(c, job_id):
    profile = dict(c.profile or {})
    reviewed = dict(profile.get("reviewed") or {})
    week = list(reviewed.get(c.week, []))
    if job_id not in week:
        week.append(job_id)
        reviewed = {c.week: week}  # only this week's count matters
        profile["reviewed"] = reviewed
        save_profile(c.student, profile)
        c.profile = profile


def reviewed_count(c):
    return len(((c.profile or {}).get("reviewed") or {}).get(c.week, []))


def tailored_count(c):
    return len((c.profile or {}).get("tailored") or {})


def employer(job):
    company = display_employer(job)
    return "Employer: check posting" if company == "Not stated" else company
