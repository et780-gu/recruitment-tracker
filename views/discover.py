"""Today's list (the v1 app screen): every published internship with filters, evidence, resume match and alumni.

Public: anyone can browse. Saving a role or contacting an alum asks the visitor to sign in.
"""
from datetime import date, datetime
import re
from zoneinfo import ZoneInfo

import streamlit as st

from services.description import clean_title
from services.employer_names import display_employer
from services.job_filters import UNKNOWN
from services.mba_search import masters_eligibility, mba_evidence, summer_internship_evidence
from services.resume_match import compare_skills
from storage import save_status
from views import ui
from views.context import ctx, first_name
from views.shared import logo_html

TZ = ZoneInfo("America/New_York")
ON = "text-decoration: none; color: #FFFFFF; background: rgba(255,255,255,0.1); padding: 9px 14px; border-radius: 8px; font-weight: 500"
OFF = "text-decoration: none; color: #B7BBC6; padding: 9px 14px; border-radius: 8px"
AREAS = {"Finance": {"Finance", "Investment banking", "Investment management"}, "Strategy and consulting": {"Corporate strategy", "Consulting", "General management"},
         "Marketing": {"Marketing", "Product marketing"}, "Operations": {"Operations", "Supply chain", "Revenue operations"},
         "Product management": {"Product management"}, "Data and analytics": {"Analytics"}, "Engineering": {"Technology"}}
SPONSOR = [("any", "Any"), ("offered", "Offered"), ("not", "Not offered"), ("unstated", "Not stated")]
EXPERIENCE = [("any", "Any"), ("0-2", "0–2 yrs"), ("3-5", "3–5 yrs")]
PAGE = 12


def sponsor_kind(visas):
    if "Sponsorship offered" in visas:
        return "offered"
    if "Sponsorship not offered" in visas:
        return "not"
    return "unstated"


def evidence_chip(job):
    if re.search(r"\bMBA\b", job["title"]):
        return "MBA in title"
    if re.search(r"master", job["title"], re.I):
        return "Master’s in title"
    if mba_evidence(job):
        return "MBA eligible"
    if masters_eligibility(job):
        return "Master’s eligible"
    return ""


def state():
    return st.session_state.setdefault("today_filters", {"sponsor": "any", "exp": "any", "areas": [], "confirmed": False, "explicit": False,
                                                  "q": "", "shown": PAGE, "sel": None, "saved_only": False})


def render():
    c = ctx()
    f = state()
    entries = c.metadata
    rows = []
    for job in c.jobs:
        years, visas, minimum, due = entries[job["id"]]["details"]
        rows.append((job, visas, minimum, due))
    counts = {key: sum(1 for _, visas, _, _ in rows if key == "any" or sponsor_kind(visas) == key) for key, _ in SPONSOR}

    picked = []
    query = f["q"].lower().strip()
    wanted = set().union(*(AREAS[a] for a in f["areas"])) if f["areas"] else set()
    for job, visas, minimum, due in rows:
        entry = entries[job["id"]]
        if f["saved_only"] and job["id"] not in c.saved:
            continue
        if f["sponsor"] != "any" and sponsor_kind(visas) != f["sponsor"]:
            continue
        if f["exp"] == "0-2" and not (minimum is not None and minimum <= 2):
            continue
        if f["exp"] == "3-5" and not (minimum is not None and 3 <= minimum <= 5):
            continue
        if wanted and not wanted.intersection(entry["categories"]):
            continue
        if f["confirmed"] and due is None:
            continue
        if f["explicit"] and not masters_eligibility(job):
            continue
        if query and query not in entry["searchable"]:
            continue
        picked.append((job, visas, minimum, due))
    picked.sort(key=lambda r: (r[3] is None, r[3] or date.max, r[0]["title"].casefold()))
    visible = picked[: f["shown"]]
    selected = f["sel"] if f["sel"] in [r[0]["id"] for r in visible] else (visible[0][0]["id"] if visible else None)

    cards = []
    for job, visas, minimum, due in visible:
        company = display_employer(job)
        on = job["id"] == selected
        chip = evidence_chip(job)
        fit, fit_style = "Resume fit: sign in", ("1px dashed #CFCCC4", "transparent", "#5B5F6A")
        if c.active_skills is not None:
            posting, matched = compare_skills(c.active_skills, job.get("description", ""))
            if posting:
                fit = f"Resume fit: {len(matched)} of {len(posting)} skills"
                fit_style = ("0", "#DCE3FF", "#1A34C8") if matched else ("1px dashed #CFCCC4", "transparent", "#5B5F6A")
            else:
                fit = "Resume fit: no skills listed"
        elif c.uid:
            fit = "Resume fit: upload a resume"
        cards.append(dict(id=job["id"], logo=logo_html(company), title=clean_title(job["title"], company), src=(job.get("source") or "").upper(),
                          company="Employer not listed" if company == "Not stated" else company, loc=job.get("location") or UNKNOWN,
                          hasEvidence=bool(chip), evidence=chip, sponsor="Sponsorship: " + (job.get("sponsorship") or UNKNOWN),
                          deadline="Deadline: " + (due.isoformat() if due else (job.get("deadline") or UNKNOWN)),
                          fit=fit, fitBorder=fit_style[0], fitBg=fit_style[1], fitFg=fit_style[2],
                          saved=("Saved · " + c.saved[job["id"]]) if job["id"] in c.saved else "",
                          border="1.5px solid #2B4CFF" if on else "1px solid #E3E1DB",
                          shadow="0 6px 20px rgba(43,76,255,0.12)" if on else "none", pick=f"pick:{job['id']}"))

    sel = None
    if selected:
        job, visas, minimum, due = next(r for r in visible if r[0]["id"] == selected)
        company = display_employer(job)
        proof = masters_eligibility(job) or {}
        quote = mba_evidence(job) or proof.get("degree_evidence") or ""
        visa_text = "; ".join(dict.fromkeys(visas.values())) if visas else ""
        quote = ("Eligibility: “" + quote[:240] + "”") if quote else "No eligibility wording found in the posting."
        if visa_text:
            quote += " Work authorization: “" + visa_text[:200] + "”"
        facts = [{"label": "Sponsorship", "value": job.get("sponsorship") or (", ".join(visas) if visas else UNKNOWN)},
                 {"label": "Experience", "value": f"{minimum}+ years" if minimum is not None else (job.get("experience") or UNKNOWN)},
                 {"label": "Due date", "value": due.isoformat() if due else (job.get("deadline") or UNKNOWN)},
                 {"label": "Term", "value": summer_internship_evidence(job) or UNKNOWN}]
        match, alts, no_match, match_page, match_link = None, [], "", "", ""
        if c.active_skills is not None:
            posting, matched = compare_skills(c.active_skills, job.get("description", ""))
            text = (f"Your resume shows {len(matched)} of the {len(posting)} skills this posting names: {', '.join(sorted(matched))}."
                    if matched else ("The posting names skills your resume doesn’t show yet: " + ", ".join(sorted(posting)) + "." if posting
                                     else "The posting names none of the skills we track, so read it in full."))
            tailored = (c.profile or {}).get("tailored") or {}
            mine = tailored.get(job["id"])
            match = {"name": f"Tailored for this role" if mine else "Base resume", "tag": "RECOMMENDED" if matched else "CHECK", "text": text}
            alts = ["Base resume"] if mine else [f'Tailored · {v["company"]}' for k, v in list(tailored.items())[:1]]
        elif c.uid:
            no_match, match_page, match_link = "Upload your resume to see how it matches this role.", "upload", "Upload resume"
        else:
            no_match, match_page, match_link = "Sign in to see how your resume matches this role.", "signin", "Sign in"
        alumni = [{"ini": "".join(x[0] for x in p["name"].split()[:2]), "name": p["name"], "cls": p.get("cls", "Alum"), "role": p.get("role", "")}
                  for p in c.alumni_by_employer.get(company.casefold(), ()) if c.uid or not p.get("real")]
        is_saved = job["id"] in c.saved
        sel = dict(id=job["id"], logo=logo_html(company, 32), company="Employer not listed" if company == "Not stated" else company,
                   title=clean_title(job["title"], company), loc=job.get("location") or UNKNOWN, url=job.get("url") or "", facts=facts, quote=quote,
                   saveLabel=("Saved ✓" if is_saved else "Save role"), saveBg="#14694A" if is_saved else "#0B0D12",
                   matchNote="Your resume" if c.active_skills is not None else "", match=match, alts=alts, noMatch=no_match,
                   matchPage=match_page, matchLink=match_link, alumni=alumni, noAlumni=not alumni, peopleNote=c.alumni_note if c.uid or not c.alumni_real else "Sign in to see alumni",
                   companyUpper=("THIS EMPLOYER" if company == "Not stated" else company.upper()))

    now = datetime.now(TZ)
    try:
        refreshed = datetime.fromisoformat(str(c.published_at)).astimezone(TZ)
        refreshed_text = f"Refreshed {refreshed:%b} {refreshed.day}, {refreshed.hour % 12 or 12}:{refreshed:%M} {'AM' if refreshed.hour < 12 else 'PM'} ET"
    except (TypeError, ValueError):
        refreshed_text = "Refresh time not stated"
    sources = len({(job.get("source") or "Unknown") for job in c.jobs})
    saved_count = len(c.saved)
    tabs = [{"label": "Today", "act": "view", "arg": "all", "style": OFF if f["saved_only"] else ON, "current": None if f["saved_only"] else "page"},
            {"label": f"Saved · {saved_count}", "act": "view", "arg": "saved", "style": ON if f["saved_only"] else OFF, "current": "page" if f["saved_only"] else None},
            {"label": "Applications", "act": "nav", "arg": "tracker", "style": OFF, "current": None},
            {"label": "My resumes", "act": "nav", "arg": "resume", "style": OFF, "current": None},
            {"label": "Alumni", "act": "nav", "arg": "people", "style": OFF, "current": None}]
    user = ({"page": "dashboard", "initial": first_name(c)[:1].upper(), "label": (c.profile or {}).get("name") or "Your dashboard"}
            if c.uid else {"page": "signin", "initial": "→", "label": "Sign in"})
    header = ui.render("_today_header", tabs=tabs, query=f["q"], user=user)

    opt = lambda key, label, count: {"label": label, "count": count, "pressed": "true" if f["sponsor"] == key else "false",
                                     "bg": "#0B0D12" if f["sponsor"] == key else "#FFFFFF", "fg": "#FFFFFF" if f["sponsor"] == key else "#0B0D12",
                                     "border": "1px solid #0B0D12" if f["sponsor"] == key else "1px solid #D6D4CD", "pick": f"sponsor:{key}"}
    exp_opts = [{"label": label, "pick": f"exp:{key}", "pressed": "true" if f["exp"] == key else "false",
                 "style": "background: #0B0D12; color: #FFFFFF; border: 1px solid #0B0D12" if f["exp"] == key else "background: transparent; color: #0B0D12; border: 1px solid #D6D4CD"}
                for key, label in EXPERIENCE]
    areas = [{"label": name, "on": name in f["areas"], "act": f"area:{name}"} for name in AREAS]
    empty_title, empty_body = "", ""
    if not picked:
        if f["sponsor"] == "offered":
            empty_title = "No roles with explicit sponsorship wording today"
            empty_body = f"We only use this label when the employer says so. {counts['unstated']} roles leave sponsorship unstated. You can review them under “Not stated”."
        elif f["saved_only"]:
            empty_title, empty_body = "No saved roles yet", "Save a role and it shows up here and in your tracker."
        else:
            empty_title, empty_body = "No roles match these filters", "Try fewer filters or a different search."
    html = ui.render(
        "today", header=header, sponsorOpts=[opt(k, l, counts[k]) for k, l in SPONSOR], expOpts=exp_opts, areas=areas,
        confirmed=f["confirmed"], explicit=f["explicit"], refreshed=refreshed_text,
        sources=f"{len(c.jobs)} listings from {sources} source types. Failed sources keep their last good results.",
        kicker=f"{now:%a}, {now:%b} {now.day} · today's list".upper(),
        heading=f"{len(picked)} internship{'s' if len(picked) != 1 else ''}" + (" saved" if f["saved_only"] else " for you"),
        visible=cards, more=len(picked) > len(visible), isEmpty=not picked, emptyTitle=empty_title, emptyBody=empty_body,
        atEnd=bool(picked) and len(visible) >= len(picked), shownCount=len(picked), sel=sel)
    ui.screen(html, key="today", on_event=lambda e: handle(c, e))


def handle(c, event):
    f = state()
    act, arg = event.get("act") or "", event.get("arg")
    if act == "nav":
        ui.nav(arg)
    elif act == "view":
        f.update(saved_only=arg == "saved", shown=PAGE, sel=None)
    elif act.startswith("sponsor:"):
        f.update(sponsor=act.split(":", 1)[1], shown=PAGE, sel=None)
    elif act.startswith("exp:"):
        f.update(exp=act.split(":", 1)[1], shown=PAGE, sel=None)
    elif act.startswith("area:"):
        name = act.split(":", 1)[1]
        areas = set(f["areas"])
        areas.symmetric_difference_update({name})
        f.update(areas=[a for a in AREAS if a in areas], shown=PAGE, sel=None)
    elif act in ("confirmed", "explicit"):
        f.update(**{act: bool(event.get("checked")), "shown": PAGE, "sel": None})
    elif act == "search":
        f.update(q=(event.get("fields") or {}).get("q", "")[:120], shown=PAGE, sel=None)
    elif act.startswith("pick:"):
        f["sel"] = act.split(":", 1)[1]
    elif act == "more":
        f["shown"] += PAGE
    elif act == "save" and arg:
        if not c.uid:
            ui.nav("signin")
        elif arg not in c.saved:
            save_status(c.student, arg, "Saved")
    elif act == "contact" and arg:
        if not c.uid:
            ui.nav("signin")
        else:
            st.session_state["people_sel"] = arg
            ui.nav("people")
