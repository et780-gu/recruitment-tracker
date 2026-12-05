"""Onboarding (journey screens 2 to 4): base résumé, goals, first weekly plan."""
import base64
from datetime import date, timedelta
from pathlib import PurePath
from zoneinfo import ZoneInfo

import streamlit as st

from demo_data import SAMPLE_RESUME_FULL
from services.plan import CONTACT_FIRST, FUNCTIONS, HOURS, INDUSTRIES, LOCATIONS, ROLE_COUNTS, SPONSORSHIP, weekly_plan
from services.resume_match import extract_text, skills_in
from services.resume_profile import checks, from_lines, parse, to_lines
from storage import save_profile
from views import ui
from views.chrome import app_header, onboard_header
from views.context import ctx, first_name, pipeline, stage_of, weekly_roles
from views.shared import polish_target

TZ = ZoneInfo("America/New_York")
SECTIONS = [("education", "EDUCATION"), ("experience", "EXPERIENCE"), ("skills", "SKILLS AND LANGUAGES")]
HINTS = {"education": "One line each: Degree · School · Year", "experience": "One line each: Title · Organisation · 2021 – 2025. Add a detail line starting with a dash.",
         "skills": "One skill or language per line, or separate them with commas"}


def next_step(profile):
    profile = profile or {}
    if not profile.get("resume"):
        return "upload"
    if not profile.get("goals_set"):
        return "goals"
    return "plan"


def today():
    return date.today()


def _save(c, **changes):
    profile = dict(c.profile or {}, **changes)
    save_profile(c.student, profile)
    c.profile = profile
    return profile


def store_resume(c, name, data):
    try:
        text = extract_text(name, data)
    except ValueError as error:
        st.session_state["upload_error"] = str(error)
        return
    except Exception:
        st.session_state["upload_error"] = "We couldn't read that file. Try a text-based PDF, DOCX or TXT."
        return
    pages = None
    if name.lower().endswith(".pdf"):
        from io import BytesIO
        from pypdf import PdfReader
        pages = len(PdfReader(BytesIO(data)).pages)
    stamp = today()
    resume = {"name": name, "size": len(data), "kind": PurePath(name).suffix.upper().lstrip(".") or "TXT", "pages": pages,
              "text": text, "skills": sorted(skills_in(text)), "parsed": parse(text), "uploaded": f"{stamp:%b} {stamp.day}"}
    st.session_state.pop("upload_error", None)
    st.session_state.pop("edit_section", None)
    _save(c, resume=resume)


# ---------- Screen 2: upload ----------

def render_upload():
    c = ctx()
    resume = c.resume or {}
    parsed = resume.get("parsed") or {}
    editing = st.session_state.get("edit_section")
    sections = []
    if resume:
        for i, (key, label) in enumerate(SECTIONS):
            entries = [dict(e, org=(" · " + e["org"]) if e["org"] else "", ok=not e["check"]) for e in parsed.get(key, [])] if key != "skills" else []
            sections.append(dict(id=key, label=label, border="none" if i == len(SECTIONS) - 1 else "1px solid #ECEAE4",
                                 editing=editing == key, isEntries=key != "skills" and editing != key, isSkills=key == "skills" and editing != key,
                                 entries=entries, skills=parsed.get("skills", []), none=not parsed.get(key),
                                 gap="10px" if key == "education" else "14px", editAct="cancel_edit" if editing == key else "edit",
                                 editLabel="Close" if editing == key else "Edit", text=to_lines(parsed, key), rows=6, hint=HINTS[key]))
    n = checks(parsed) if parsed else 0
    file = None
    if resume:
        size = f"{max(1, round(resume['size'] / 1024))} KB"
        meta = " · ".join(p for p in (f"{resume['pages']} page{'s' if resume['pages'] != 1 else ''}" if resume.get("pages") else "", size, "read " + resume["uploaded"]) if p)
        file = {"name": resume["name"], "kind": resume["kind"][:4], "meta": meta}
    html = ui.render("upload", header=onboard_header(1), file=file, sections=sections, empty=not resume,
                     checks=f"{n} item{'s' if n != 1 else ''} to check" if n else None, error=st.session_state.get("upload_error", ""),
                     continueBg="#0B0D12" if resume else "#9A9DA6")
    ui.screen(html, key="upload", on_event=lambda e: handle_upload(c, e))


def handle_upload(c, event):
    act, arg, fields = event.get("act"), event.get("arg"), event.get("fields") or {}
    if act == "upload" and event.get("file"):
        f = event["file"]
        try:
            data = base64.b64decode(f.get("b64", ""), validate=True)
        except Exception:
            st.session_state["upload_error"] = "We couldn't read that file. Try again."
            return
        store_resume(c, f.get("name") or "resume.txt", data)
    elif act == "sample":
        store_resume(c, "Sample_Resume_Alex_Rivera.txt", SAMPLE_RESUME_FULL.encode("utf-8"))
    elif act == "edit":
        st.session_state["edit_section"] = arg
    elif act == "cancel_edit":
        st.session_state.pop("edit_section", None)
    elif act == "save_edit" and arg and c.resume:
        resume = dict(c.resume, parsed=from_lines(c.resume["parsed"], arg, fields.get("edit_text", "")))
        if arg == "skills":
            resume["skills"] = sorted(set(c.resume.get("skills", [])) | skills_in(", ".join(resume["parsed"]["skills"])))
        _save(c, resume=resume)
        st.session_state.pop("edit_section", None)
    elif act == "continue":
        if c.resume:
            ui.nav("goals")
        else:
            st.session_state["upload_error"] = "Upload your résumé, or use the sample, to continue."
    elif act == "save_exit":
        ui.nav("landing")
    elif act == "nav":
        ui.nav(arg)


# ---------- Screen 3: goals (also opened from Settings) ----------

def options(values, chosen, multi=False):
    chosen = chosen if multi else [chosen]
    return [{"label": str(v), "cls": "on" if v in chosen or str(v) in map(str, chosen) else "", "pressed": "true" if v in chosen else "false"}
            for v in values]


def render_goals():
    c = ctx()
    g = c.goals
    from_settings = st.query_params.get("from") == "settings" or (c.profile or {}).get("onboarded")
    join = lambda a: ", ".join(a) if a else "Any"
    fit = (c.goals["chats"] * 45 + c.goals["roles"] * 6 + 45) <= {"2–4": 240, "5–8": 480, "9+": 900}[g["hours"]]
    html = ui.render(
        "goals", header=app_header(c, "settings") if from_settings else onboard_header(2),
        kicker="SETTINGS · GOALS AND TARGETS" if from_settings else "STEP 3 OF 4",
        chats=g["chats"], jobs=g["roles"], hours=g["hours"],
        jobOpts=options(ROLE_COUNTS, g["roles"]), hourOpts=options(HOURS, g["hours"]),
        sponsorOpts=options(SPONSORSHIP, g["sponsorship"] if g["sponsorship"] in SPONSORSHIP else "Prefer not to say"),
        whoOpts=options(CONTACT_FIRST, g["contact_first"]),
        industries=options(list(INDUSTRIES), g.get("industries", []), multi=True),
        roles=options(list(FUNCTIONS), g.get("functions", []), multi=True),
        locations=options(list(LOCATIONS), g.get("locations", []), multi=True),
        indText=join(g.get("industries", [])), roleText=join(g.get("functions", [])), locText=join(g.get("locations", [])),
        fitNote=("This plan fits the time you have. We allow about 45 minutes per coffee chat, including prep and a thank-you note." if fit
                 else "This plan needs more than the time you chose. Consider fewer chats or roles."),
        buildLabel="Save changes" if from_settings else "Build my plan", backPage="settings" if from_settings else "upload")
    ui.screen(html, key="goals", on_event=lambda e: handle_goals(c, e, from_settings))


def handle_goals(c, event, from_settings):
    act, f = event.get("act"), event.get("fields") or {}
    if act == "build":
        goals = dict(c.goals)
        goals.update(chats=int(f.get("chats", goals["chats"])), roles=int(f.get("roles") or goals["roles"]),
                     hours=f.get("hours") or goals["hours"], industries=list(f.get("industries") or [])[:3],
                     functions=list(f.get("functions") or [])[:3], locations=list(f.get("locations") or []),
                     sponsorship=f.get("sponsorship") or goals["sponsorship"], contact_first=f.get("contact_first") or goals["contact_first"])
        goals.pop("interests", None)
        _save(c, goals=goals, goals_set=True)
        st.session_state.pop("_ranked", None)
        ui.nav("settings" if from_settings else "plan")
    elif act == "save_exit":
        ui.nav("landing")
    elif act == "nav":
        ui.nav(event.get("arg"))


# ---------- Screen 4: first weekly plan ----------

def minutes(m):
    return f"{m // 60} hr" if m >= 60 and m % 60 == 0 else f"{m} min"


def render_plan():
    c = ctx()
    g = c.goals
    monday = date.fromisoformat(c.week)
    sunday = monday + timedelta(days=6)
    roles = weekly_roles(c)
    target = polish_target(c)
    names = [f'{p["name"]} ({p["company"]})' for p in pipeline(c) if stage_of(p["name"], c) == "suggested"][: g["chats"]]
    tasks = weekly_plan(g, target["title"] if target else None, names)
    rows = [dict(day=t["day"].upper(), title=t["title"], detail=t["detail"], time=minutes(t["minutes"]),
                 border="none" if i == len(tasks) - 1 else "1px solid #ECEAE4") for i, t in enumerate(tasks)]
    bits = [", ".join(g.get("industries", [])).lower(), ", ".join(g.get("functions", [])).lower() + (" roles" if g.get("functions") else ""),
            " and ".join(g.get("locations", []))]
    built = "; ".join(b for b in bits if b) or "all career areas and locations"
    hours = {"2–4": "2 to 4", "5–8": "5 to 8", "9+": "9 or more"}[g["hours"]]
    next_monday = monday + timedelta(days=7)
    first = g["roles"] - g["roles"] // 2
    html = ui.render(
        "plan", header=onboard_header(3), kicker=f"STEP 4 OF 4 · MON {monday:%b} {monday.day} – SUN {sunday:%b} {sunday.day}".upper(),
        title=f"Your first week, {first_name(c)}", lead=f"Built from your goals: {built}. About {hours} hours in total.",
        chats=g["chats"], chatsNote=f"notes drafted for {len(names)} alumni" if names else "notes drafted from the People page",
        roles=min(g["roles"], len(c.ranked)), rolesNote=f"new matches, shown {first} at a time", tailorNote="for your strongest match",
        tasks=rows, nextNote=f"Your next plan arrives Monday, {next_monday:%b} {next_monday.day}. It builds on what you finish this week and carries over anything left.")
    ui.screen(html, key="plan", on_event=lambda e: handle_plan(c, e))


def handle_plan(c, event):
    act = event.get("act")
    if act == "start":
        _save(c, onboarded=True, started=c.week)
        ui.nav("dashboard")
    elif act == "save_exit":
        ui.nav("landing")
    elif act == "nav":
        ui.nav(event.get("arg"))
