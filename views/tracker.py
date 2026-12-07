"""Application tracker (journey screen 9): every saved role, its status, resume version and next step."""
from datetime import date, timedelta

import streamlit as st

from services.description import clean_title
from services.employer_names import display_employer
from services.job_filters import UNKNOWN
from storage import remove_application, save_profile, save_status
from views import ui
from views.chrome import app_header
from views.context import ctx, legacy_jobs
from views.shared import logo_html, polish_target

STATUS_OPTIONS = ["Saved", "Applied", "Interviewing", "Offer", "Rejected", "Drop"]
LABEL = {"Rejected": "Closed · not selected", "Drop": "Closed · not a fit"}
TAB = {"Saved": "Saved", "Applied": "Applied", "Interviewing": "Interviewing", "Offer": "Offer", "Rejected": "Closed", "Drop": "Closed"}
COLORS = {"Saved": ("#F1EFEA", "#0B0D12"), "Applied": ("#DCE3FF", "#1A34C8"), "Interviewing": ("#DDF3E9", "#14694A"),
          "Offer": ("#DDF3E9", "#14694A"), "Closed": ("#ECEAE4", "#4A4E58")}


def friday(week):
    d = date.fromisoformat(week) + timedelta(days=4)
    return f"{d:%a}, {d:%b} {d.day}"


def render():
    c = ctx()
    flt = st.session_state.get("tracker_filter", "All")
    jobs = {job["id"]: job for job in legacy_jobs(c)}
    applied_on = (c.profile or {}).get("applied_on") or {}
    tailored = (c.profile or {}).get("tailored") or {}
    rows, deadlines = [], []
    for job_id, status in c.saved.items():
        job = jobs.get(job_id)
        if not job:
            continue
        tab = TAB.get(status, "Saved")
        company = display_employer(job)
        version = tailored.get(job_id)
        due = job.get("deadline") or UNKNOWN
        if due != UNKNOWN:
            deadlines.append((due, job["title"]))
        applied = applied_on.get(job_id, "—")
        nxt = {"Saved": f"Apply by {friday(c.week)} (your plan)", "Applied": "Check the posting for updates in two weeks",
               "Interviewing": "Prepare with an alum on People", "Offer": "Review the offer and deadline", "Closed": "Closed"}[tab]
        bg, fg = COLORS[tab]
        rows.append(dict(id=job_id, logo=logo_html(company, 22), title=clean_title(job["title"], company),
                         company=f'{"Employer not listed" if company == "Not stated" else company} · {job.get("location") or UNKNOWN}',
                         url=job.get("url") or "", tab=tab, stbg=bg, stfg=fg,
                         options=[{"value": o, "label": LABEL.get(o, o), "selected": o == status} for o in STATUS_OPTIONS],
                         resume=(f'Tailored · {len(version["accepted"])} of {version["total"]} edits' if version else ("Base resume" if c.resume else "—")),
                         applied=applied, next=nxt, deadline=due, dlbg="#F1EFEA" if due == UNKNOWN else "#DCE3FF",
                         dlfg="#4A4E58" if due == UNKNOWN else "#1A34C8"))
    labels = ["All", "Saved", "Applied", "Interviewing", "Offer", "Closed"]
    tabs = []
    for label in labels:
        on = label == flt
        tabs.append(dict(label="All roles" if label == "All" else label, count=len(rows) if label == "All" else sum(r["tab"] == label for r in rows),
                         on="true" if on else "false", bg="#0B0D12" if on else "#FFFFFF", fg="#FFFFFF" if on else "#0B0D12",
                         border="1px solid #0B0D12" if on else "1px solid #E3E1DB", pick=f"filter:{label}"))
    shown = [r for r in rows if flt == "All" or r["tab"] == flt]
    empty = ""
    if not rows:
        empty = "No roles yet. Save roles from Jobs or Today's list and they appear here."
    elif not shown:
        empty = "Nothing here yet. When you move a role to this stage, it shows up here."
    reminder = ("We remind you 3 days before a confirmed deadline. " +
                (f"Your next confirmed deadline: {sorted(deadlines)[0][1]} on {sorted(deadlines)[0][0]}." if deadlines
                 else "None of your saved roles has a confirmed deadline yet, so check each posting directly."))
    target = polish_target(c)
    version = tailored.get(target["id"]) if target else None
    if target and version:
        plan_note, cta = f"Apply to your top 2 saved roles by Friday. Your tailored resume for {display_employer(target)} has {len(version['accepted'])} of {version['total']} edits.", "Open the polisher"
    elif target:
        plan_note, cta = f"Apply to your top 2 saved roles by Friday. Tailor your resume for {target['title']} first.", "Start tailoring"
    else:
        plan_note, cta = "Save two roles you want to apply to this week, then tailor your resume for the first one.", "Start tailoring"
    html = ui.render("tracker", header=app_header(c, "tracker"), tabs=tabs, rows=shown, empty=empty, reminder=reminder,
                     planNote=plan_note, planCta=cta)
    ui.screen(html, key="tracker", on_event=lambda e: handle(c, e))


def handle(c, event):
    act, arg = event.get("act"), event.get("arg")
    if act == "nav":
        ui.nav(arg)
    elif act and act.startswith("filter:"):
        st.session_state["tracker_filter"] = act.split(":", 1)[1]
    elif act == "status" and arg and event.get("value") in STATUS_OPTIONS:
        save_status(c.student, arg, event["value"])
        if event["value"] == "Applied":
            profile = dict(c.profile or {})
            d = date.today()
            profile["applied_on"] = dict(profile.get("applied_on") or {}, **{arg: f"{d:%b} {d.day}"})
            save_profile(c.student, profile)
    elif act == "remove" and arg:
        remove_application(c.student, arg)
    elif act == "add":
        st.session_state["jobs_tab"] = "all"
        ui.nav("jobs")
