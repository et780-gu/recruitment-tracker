"""Resume polisher (journey screen 6): tailor the base resume for one role, one accepted suggestion at a time."""
from datetime import date

import streamlit as st

from services.employer_names import display_employer
from services.resume_layout import blocks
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
    """The whole resume as paper blocks, in its own order, with accepted changes highlighted."""
    changed = {card["after"].strip(): (ASK if card["kind"] == "NEEDS YOUR INPUT" else HL)
               for card in cards if card["id"] in accepted and card.get("after")}
    skills_changed = any(card["id"] == "k0" and card["id"] in accepted for card in cards)
    rows, name, contact = [], "", []
    for b in blocks(text):
        if b["kind"] == "name":
            name = b["text"].upper()
            continue
        if b["kind"] == "contact":
            contact.append(b["text"])
            continue
        bg = next((color for after, color in changed.items() if b["text"] == after or b["text"].startswith(after)), "transparent")
        if bg == "transparent" and skills_changed and "skill" in b.get("section", "").lower() and b["kind"] != "heading":
            bg = HL
        rows.append({"text": b["text"], "right": b.get("right", ""), "bg": bg, "isHeading": b["kind"] == "heading",
                     "isEntry": b["kind"] == "entry", "isBullet": b["kind"] == "bullet", "isText": b["kind"] == "text"})
    return dict(name=name, contact=" · ".join(contact), rows=rows)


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

    parts = preview(tailored, cards, set(accepted)) if text else dict(name="", contact="", rows=[])
    missing, missing_page, missing_link = "", "", ""
    if not text:
        missing, missing_page, missing_link = "Upload your base resume to start tailoring.", "upload", "Upload resume"
    elif not job:
        missing, missing_page, missing_link = "Pick a role to tailor for.", "jobs", "Open Jobs"
    no_sugs = ""
    if text and job and not cards:
        no_sugs = "Your resume already leads with what this posting asks for. Read the posting once more, then save this version."
    theme_rows = [{"label": label, "bg": "#DCE3FF" if hit else "#F1EFEA", "fg": "#1A34C8" if hit else "#4A4E58"} for label, hit in themes(text, job.get("description", "") if job else "")]
    is_saved = bool(saved) and sorted(saved.get("accepted", [])) == sorted(accepted)
    html = ui.render(
        "resume", header=app_header(c, "resume"), logo=logo_html(company, 32) if job else "?", role=job["title"] if job else "No role selected",
        subtitle=f"From your base resume · {len(accepted)} of {len(cards)} suggestions applied" if cards else "From your base resume",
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
