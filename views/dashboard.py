"""Dashboard (journey screen 5): weekly checklist, progress, roles, people to contact and the polisher card."""
from datetime import date, datetime
from urllib.parse import quote
from zoneinfo import ZoneInfo

import streamlit as st

from services.description import clean_title
from services.employer_names import display_employer
from services.plan import MESSAGE_KIND, NEXT_ACTION, STAGES, message, weekly_plan
from services.tailor import suggestions
from storage import save_contact, save_profile, save_status, set_task, tasks_done
from views import ui
from views.chrome import app_header
from views.context import ctx, first_name, pipeline, stage_of, weekly_roles
from views.shared import (FIT_COLORS, alumni_label, logo_html, mark_reviewed, polish_target, reviewed_count, school_of,
                          student_focus, tailored_count)

TZ = ZoneInfo("America/New_York")
STATUS = {"suggested": ("New", "#DCE3FF", "#1A34C8"), "sent": ("Sent", "#F1EFEA", "#4A4E58"), "replied": ("Replied", "#DDF3E9", "#14694A"),
          "booked": ("Booked", "#DDF3E9", "#14694A"), "met": ("Met", "#F1EFEA", "#4A4E58")}


def linkedin_search(company, school):
    return "https://www.linkedin.com/search/results/people/?keywords=" + quote(f"{company} {school}")


def person_view(c, person, roles):
    stage = stage_of(person["name"], c)
    school = school_of(c)
    focus, goal = student_focus(c)
    open_roles = sum(display_employer(job).casefold() == person["company"].casefold() for job, _, _ in roles)
    why = (f"{person['company']} has {open_roles} of your roles this week, and {person['name'].split()[0]} can tell you how the team hires."
           if open_roles else (f"{person.get('relation') or 'A contact'} at {person['company']}, in a role close to your targets." if person.get("real")
                               else f"A fictional alum at {person['company']} in a role close to your targets."))
    msg = message(stage, person["name"], person["company"], (c.profile or {}).get("name", ""), school, focus, goal)
    return {"name": person["name"], "first": person["name"].split()[0], "why": why, "kind": MESSAGE_KIND[stage].upper(),
            "msg": msg, "count": len(msg), "linkedin": person.get("url") or linkedin_search(person["company"], school),
            "next": NEXT_ACTION.get(stage, "")}


def render():
    c = ctx()
    now = datetime.now(TZ)
    today = now.date()
    roles = weekly_roles(c)
    people = pipeline(c)[:3]
    done = tasks_done(c.student, c.week)
    names = [f'{p["name"]} ({p["company"]})' for p in pipeline(c) if stage_of(p["name"], c) == "suggested"][: c.goals["chats"]]
    target = polish_target(c)
    tasks = weekly_plan(c.goals, target["title"] if target else None, names)
    replied = [p for p in pipeline(c) if stage_of(p["name"], c) == "replied"]

    started = date.fromisoformat((c.profile or {}).get("started", c.week))
    week_no = max(1, (date.fromisoformat(c.week) - started).days // 7 + 1)
    hour = now.hour
    greeting = "Good morning" if hour < 12 else "Good afternoon" if hour < 18 else "Good evening"

    booked = sum(info["stage"] in ("booked", "met") for info in c.contacts.values())
    reviewed = reviewed_count(c)
    tailored = tailored_count(c)
    pct = lambda a, b: f"{min(100, round(100 * a / b)) if b else 0}%"
    goals = [{"label": "Coffee chats booked", "value": f"{booked} / {c.goals['chats']}", "pct": pct(booked, c.goals["chats"])},
             {"label": "Roles reviewed", "value": f"{reviewed} / {c.goals['roles']}", "pct": pct(reviewed, c.goals["roles"])},
             {"label": "Resumes tailored", "value": f"{min(tailored, 1)} / 1", "pct": pct(min(tailored, 1), 1)}]

    task_rows = []
    for i, t in enumerate(tasks):
        d = t["id"] in done
        cta, page = None, None
        if t["id"] == "wed":
            cta, page = "Open polisher", "resume"
        elif t["id"] == "thu":
            cta, page = ("See reply" if replied else "Open People"), "people"
        task_rows.append(dict(day=t["day"].upper(), title=t["title"], sub=t["detail"], cta=cta, page=page, hasCta=bool(cta) and not d,
                              rowbg="#FAFBFF" if cta and not d and t["id"] == "wed" else "#FFFFFF",
                              boxbg="#2B4CFF" if d else "#FFFFFF", boxborder="1px solid #2B4CFF" if d else "1.5px solid #CFCCC4",
                              fg="#5B5F6A" if d else "#0B0D12", strike="line-through" if d else "none",
                              aria=("Mark not done: " if d else "Mark done: ") + t["title"], toggle=f"task:{t['id']}"))

    jobs = []
    for job, label, _ in roles[:4]:
        company = display_employer(job)
        bg, fg = FIT_COLORS[label]
        saved = job["id"] in c.saved
        jobs.append(dict(id=job["id"], logo=logo_html(company), title=clean_title(job["title"], company),
                         company="Employer not listed" if company == "Not stated" else company,
                         loc=job.get("location") or "Not stated", fit=label, fitbg=bg, fitfg=fg,
                         sponsor="Sponsorship: " + (job.get("sponsorship") or "Not stated"), alumni=alumni_label(c, company),
                         saveLabel="Saved ✓" if saved else "Save", savebg="#DDF3E9" if saved else "#F1EFEA",
                         savefg="#14694A" if saved else "#0B0D12"))

    selected = st.session_state.get("dash_person")
    if selected not in [p["name"] for p in people]:
        selected = people[0]["name"] if people else None
    people_rows = []
    for p in people:
        status, stbg, stfg = STATUS[stage_of(p["name"], c)]
        on = p["name"] == selected
        people_rows.append(dict(name=p["name"], initials="".join(x[0] for x in p["name"].split()[:2]), cls=p.get("cls", "Alum"),
                                role=f'{p.get("role", "Alum")}, {p["company"]}', status=status, stbg=stbg, stfg=stfg,
                                bg="#F3F5FF" if on else "#FFFFFF", border="1px solid #C9D3FF" if on else "1px solid transparent",
                                pick=f"person:{p['name']}"))
    sel = person_view(c, next(p for p in people if p["name"] == selected), roles) if selected else {}

    resume = c.resume or {}
    cards = suggestions(resume.get("text", ""), target.get("description", "")) if target and resume else []
    wed_done = "wed" in done
    polish = {"due": "DONE" if wed_done else ("DUE TODAY" if today.weekday() == 2 else "DUE WEDNESDAY"),
              "lead": (f"{len(cards)} suggestion{'s are' if len(cards) != 1 else ' is'} ready to tailor your base resume for" if resume
                       else "Upload your base resume to get suggestions for"),
              "role": target["title"] if target else "your top role", "job": target["id"] if target else "",
              "updated": "Updated " + resume["uploaded"] if resume.get("uploaded") else "Not uploaded yet",
              "versions": f"{tailored} saved" if tailored else "None yet"}

    html = ui.render("dashboard", header=app_header(c, "dashboard"), alumniNote=c.alumni_note,
                     kicker=f"{today:%A}, {today:%b} {today.day} · week {week_no} of your plan".upper(),
                     greeting=f"{greeting}, {first_name(c)}", goals=goals, tasks=task_rows, taskCount=len(task_rows),
                     doneCount=sum(t["id"] in done for t in tasks), roleCount=len(roles), jobs=jobs, people=people_rows,
                     sel=sel, polish=polish)
    ui.screen(html, key="dashboard", on_event=lambda event: handle(c, event))


def handle(c, event):
    act, arg = event.get("act"), event.get("arg")
    if act == "nav":
        ui.nav(arg)
    elif act and act.startswith("task:"):
        task = act.split(":", 1)[1]
        set_task(c.student, c.week, task, task not in tasks_done(c.student, c.week))
    elif act and act.startswith("person:"):
        st.session_state["dash_person"] = act.split(":", 1)[1]
    elif act == "sent" and arg:
        stage = stage_of(arg, c)
        if stage in STAGES[:-1]:
            save_contact(c.student, arg, stage=STAGES[STAGES.index(stage) + 1])
    elif act == "save" and arg:
        if arg not in c.saved:
            save_status(c.student, arg, "Saved")
        mark_reviewed(c, arg)
    elif act in ("tailor", "polish"):
        if arg:
            st.session_state["polish_job"] = arg
            mark_reviewed(c, arg)
        ui.nav("resume")
