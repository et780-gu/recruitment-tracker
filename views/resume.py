"""Résumé polisher (journey screen 6): tailor the base résumé for one role, one accepted suggestion at a time."""
from datetime import date

import streamlit as st

from services.employer_names import display_employer
from services.resume_polish import BULLET
from services.resume_profile import parse
from services.tailor import apply, suggestions, themes
from storage import save_profile, set_task
from views import ui
from views.chrome import app_header
from views.context import ctx
from views.shared import logo_html, polish_target

HL, ASK = "#E3E9FF", "#FDEBD8"


def state_for(c, job_id):
    states = st.session_state.setdefault("polish_state", {})
    if job_id not in states:
        saved = ((c.profile or {}).get("tailored") or {}).get(job_id) or {}
        states[job_id] = {"acc": list(saved.get("accepted", [])), "skip": []}
    return states[job_id]


def preview(text, cards, accepted):
    """Résumé preview parts, with accepted changes highlighted."""
    changed = {card["after"]: (ASK if card["kind"] == "NEEDS YOUR INPUT" else HL) for card in cards if card["id"] in accepted}
    found = parse(text)
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    name = lines[0] if lines else ""
    contact = lines[1] if len(lines) > 1 and ("@" in lines[1] or "·" in lines[1]) else ""
    edu = [{"org": e["org"] or e["title"], "title": (", " + e["title"]) if e["org"] else "", "dates": e["when"]} for e in found["education"]]
    exp = []
    for e in found["experience"]:
        bullets = [{"text": b, "bg": changed.get(b, "transparent")} for b in e.get("bullets", [])]
        first_moved = any(card["kind"] == "REORDER" and card["id"] in accepted and card["after"] in e.get("bullets", [])[:1] for card in cards)
        exp.append({"org": e["org"] or e["title"], "title": (", " + e["title"]) if e["org"] else "", "dates": e["when"].replace(" – ?", " –"),
                    "bullets": bullets, "bg": HL if first_moved else "transparent"})
    skills = " · ".join(found["skills"]) if (found["education"] or found["experience"]) else ""
    skills_changed = any(card["id"] == "k0" and card["id"] in accepted for card in cards)
    raw = []
    if not (found["education"] or found["experience"]):
        for line in lines[1:]:
            plain = BULLET.match(line)
            text_line = ("• " + plain.group(1)) if plain else line
            raw.append({"text": text_line, "bg": changed.get(plain.group(1).strip() if plain else line, "transparent")})
    return dict(name=name.upper(), contact=contact, edu=edu, exp=exp, skills=skills, skillsBg=HL if skills_changed else "transparent", raw=raw)


def render():
    c = ctx()
    job = polish_target(c)
    resume = c.resume or {}
    text = resume.get("text", "")
    company = display_employer(job) if job else ""
    cards = suggestions(text, job.get("description", "")) if job and text else []
    state = state_for(c, job["id"]) if job else {"acc": [], "skip": []}
    accepted = [cid for cid in state["acc"] if any(card["id"] == cid for card in cards)]
    tailored = apply(text, cards, set(accepted)) if text else ""
    saved = ((c.profile or {}).get("tailored") or {}).get(job["id"]) if job else None

    sugs = []
    for card in cards:
        a, k = card["id"] in accepted, card["id"] in state["skip"]
        sugs.append(dict(id=card["id"], tag=card["kind"], tagfg="#8A4A12" if card["kind"] == "NEEDS YOUR INPUT" else "#1A34C8",
                         state="Applied" if a else ("Skipped" if k else ""), title=card["title"], why=card["body"],
                         hasDiff=card["diff"], before=card["before"], after=card["after"],
                         border="1.5px solid #2B4CFF" if a else "1px solid #E3E1DB", alabel="Applied ✓" if a else "Accept",
                         abg="#2B4CFF" if a else "#0B0D12", afg="#FFFFFF", aborder="0", slabel="Undo" if a else ("Skipped" if k else "Skip")))

    parts = preview(tailored, cards, set(accepted)) if text else dict(name="", contact="", edu=[], exp=[], skills="", skillsBg="transparent", raw=[])
    missing, missing_page, missing_link = "", "", ""
    if not text:
        missing, missing_page, missing_link = "Upload your base résumé to start tailoring.", "upload", "Upload résumé"
    elif not job:
        missing, missing_page, missing_link = "Pick a role to tailor for.", "jobs", "Open Jobs"
    no_sugs = ""
    if text and job and not cards:
        no_sugs = "Your résumé already leads with what this posting asks for. Read the posting once more, then save this version."
    theme_rows = [{"label": label, "bg": "#DCE3FF" if hit else "#F1EFEA", "fg": "#1A34C8" if hit else "#4A4E58"} for label, hit in themes(text, job.get("description", "") if job else "")]
    is_saved = bool(saved) and sorted(saved.get("accepted", [])) == sorted(accepted)
    html = ui.render(
        "resume", header=app_header(c, "resume"), logo=logo_html(company, 32) if job else "?", role=job["title"] if job else "No role selected",
        subtitle=f"From your base résumé · {len(accepted)} of {len(cards)} suggestions applied" if cards else "From your base résumé",
        fileTitle=f"Resume - {company or 'tailored'}", saveLabel="Saved ✓" if is_saved else "Save tailored version",
        saveBg="#14694A" if is_saved else "#0B0D12", themes=theme_rows, noThemes=bool(job) and not theme_rows, sugs=sugs, noSugs=no_sugs,
        missing=missing, missingPage=missing_page, missingLink=missing_link, **parts)
    ui.screen(html, key="resume", on_event=lambda e: handle(c, e, job, cards, tailored))


def handle(c, event, job, cards, tailored):
    act, arg = event.get("act"), event.get("arg")
    if act == "nav":
        ui.nav(arg)
        return
    if act == "change":
        st.session_state["jobs_tab"] = "saved" if c.saved else "week"
        ui.nav("jobs")
        return
    if not job:
        return
    state = state_for(c, job["id"])
    if act == "accept" and arg:
        if arg not in state["acc"]:
            state["acc"].append(arg)
        state["skip"] = [x for x in state["skip"] if x != arg]
    elif act == "skip" and arg:
        if arg in state["acc"]:
            state["acc"].remove(arg)
        elif arg not in state["skip"]:
            state["skip"].append(arg)
    elif act == "save_version":
        accepted = [cid for cid in state["acc"] if any(card["id"] == cid for card in cards)]
        profile = dict(c.profile or {})
        versions = dict(profile.get("tailored") or {})
        d = date.today()
        versions[job["id"]] = {"title": job["title"], "company": display_employer(job), "accepted": accepted, "total": len(cards),
                               "text": apply(c.resume.get("text", ""), cards, set(accepted)), "saved": f"{d:%b} {d.day}"}
        profile["tailored"] = versions
        save_profile(c.student, profile)
        set_task(c.student, c.week, "wed", True)
