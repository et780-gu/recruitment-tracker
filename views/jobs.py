"""Jobs (journey screen 7): this week's ranked roles, saved roles and all roles, with the evidence behind each fit."""
import html
import re
from datetime import date

import streamlit as st

from services.employer_names import display_employer
from services.job_filters import UNKNOWN
from services.plan import STAGES
from storage import save_status
from views import ui
from views.chrome import app_header
from views.context import ctx, stage_of, weekly_roles
from views.shared import alumni_label, employer, logo_html, mark_reviewed

TAB_ON = "height: 40px; padding: 0 16px; border-radius: 9px; border: 0; background: #FFFFFF; font: inherit; font-weight: 600; cursor: pointer"
TAB_OFF = "height: 40px; padding: 0 16px; border-radius: 9px; border: 0; background: transparent; font: inherit; color: #4A4E58; cursor: pointer"
FIT = {"Strong fit": ("#DCE3FF", "#1A34C8"), "Good fit": ("#F1EFEA", "#0B0D12"), "Possible fit": ("#F1EFEA", "#0B0D12"), "Stretch": ("#FBEBDD", "#8A4A12")}
CTA = {"suggested": "Draft a note", "sent": "Follow up", "replied": "Book a chat", "booked": "Prepare", "met": "Say thanks"}
STAGE_TEXT = {"suggested": "New suggestion", "sent": "Note sent", "replied": "Replied", "booked": "Chat booked", "met": "Met"}
PAGE = 12


def why_line(reasons):
    good = [text for ok, text in reasons if ok]
    return good[0] if good else ""


def facts(c, job):
    years, visas, minimum, due = c.metadata[job["id"]]["details"]
    sponsorship = job.get("sponsorship") or (", ".join(visas) if visas else UNKNOWN)
    experience = job.get("experience") if job.get("experience") not in (None, "", UNKNOWN) else (f"{minimum}+ years" if minimum is not None else UNKNOWN)
    deadline = job.get("deadline") if job.get("deadline") not in (None, "", UNKNOWN) else (due.isoformat() if due else UNKNOWN)
    return [{"label": "Sponsorship", "value": sponsorship}, {"label": "Experience", "value": experience}, {"label": "Due date", "value": deadline}]


def about(job, limit=6000):
    """The posting's own description as short plain paragraphs (markdown and page clutter removed)."""
    text = html.unescape(str(job.get("description") or "")[:limit * 2]).replace("\xa0", " ")
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)                 # images
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)             # links -> their text
    text = re.sub(r"(?m)^\s{0,3}#{1,6}\s*", "", text)                  # headings
    text = re.sub(r"[*_]{2,}|`", "", text)
    paras = []
    for block in re.split(r"\n\s*\n", text):
        line = re.sub(r"\s+", " ", block).strip(" -*•\t")
        if len(line) < 3 or line.startswith(UNKNOWN):
            continue
        while len(line) > 700:
            cut = line.rfind(". ", 0, 600)
            cut = cut + 1 if cut > 200 else 600
            paras.append(line[:cut].strip())
            line = line[cut:].strip()
        paras.append(line)
    out, total = [], 0
    for line in paras:
        if total + len(line) > limit:
            out.append(line[: max(limit - total, 0)].rsplit(" ", 1)[0] + " …")
            break
        out.append(line)
        total += len(line)
    return out


def split_at(paras, preview=650):
    """How many paragraphs to show before "Read the full description" (about 650 characters)."""
    total = 0
    for i, para in enumerate(paras):
        total += len(para)
        if total >= preview:
            return i + 1
    return len(paras)


def render():
    c = ctx()
    tab = st.session_state.get("jobs_tab", "week")
    week = weekly_roles(c)
    saved = [row for row in c.ranked if row[0]["id"] in c.saved]
    lists = {"week": week, "saved": saved, "all": c.ranked}
    rows = lists[tab]
    shown = st.session_state.get("jobs_shown", PAGE)
    visible = rows if tab == "week" else rows[:shown]

    selected = st.session_state.get("jobs_sel")
    if selected not in [job["id"] for job, _, _ in visible]:
        selected = visible[0][0]["id"] if visible else None

    today = date.today().isoformat()
    new_today = sum(str(job.get("checked", ""))[:10] == today for job, _, _ in week)
    monday = date.fromisoformat(c.week)
    kicker = f"WEEK OF {monday:%b} {monday.day}".upper() + (f" · {new_today} NEW TODAY" if new_today else "")

    cards = []
    for job, label, reasons in visible:
        company = display_employer(job)
        bg, fg = FIT[label]
        on = job["id"] == selected
        cards.append(dict(id=job["id"], logo=logo_html(company), title=job["title"], company=employer(job), loc=job.get("location") or UNKNOWN,
                          fit=label, fitbg=bg, fitfg=fg, why=why_line(reasons), sponsor="Sponsorship: " + (job.get("sponsorship") or UNKNOWN),
                          deadline="Deadline: " + (job.get("deadline") or UNKNOWN), alumni=alumni_label(c, company),
                          saved=("Saved · " + c.saved[job["id"]]) if job["id"] in c.saved else "",
                          border="1.5px solid #2B4CFF" if on else "1px solid #E3E1DB",
                          shadow="0 6px 20px rgba(43,76,255,0.12)" if on else "none", pick=f"pick:{job['id']}", pressed="true" if on else "false"))

    sel = None
    if selected:
        job, label, reasons = next(row for row in visible if row[0]["id"] == selected)
        company = display_employer(job)
        people = []
        for person in c.alumni_by_employer.get(company.casefold(), ()):
            stage = stage_of(person["name"], c)
            people.append({"ini": "".join(x[0] for x in person["name"].split()[:2]), "name": f'{person["name"]}, {person.get("cls", "Alum")}',
                           "full": person["name"], "role": f'{person.get("role", "Alum")} · {STAGE_TEXT[stage]}', "cta": CTA[stage]})
        years, visas, minimum, due = c.metadata[job["id"]]["details"]
        stated = job.get("evidence") or ""
        evidence = "; ".join(dict.fromkeys(visas.values())) if visas else ("" if stated.startswith(UNKNOWN) else stated)
        is_saved = job["id"] in c.saved
        paras = about(job)
        sel = dict(id=job["id"], logo=logo_html(company, 32), company=employer(job), loc=job.get("location") or UNKNOWN, title=job["title"],
                   url=job.get("url") or "", facts=facts(c, job), evidence=("Posting wording: " + evidence) if evidence else "",
                   reasons=[{"text": text, "icon": "✓" if ok else "!", "bg": "#DCE3FF" if ok else "#FBEBDD", "fg": "#1A34C8" if ok else "#8A4A12"}
                            for ok, text in reasons] or [{"text": "Set your goals to see why a role fits.", "icon": "!", "bg": "#FBEBDD", "fg": "#8A4A12"}],
                   people=people, noPeople=not people, saveLabel=("Saved · " + c.saved[job["id"]]) if is_saved else "Save to tracker",
                   saveBg="#DDF3E9" if is_saved else "#FFFFFF", saveFg="#14694A" if is_saved else "#0B0D12",
                   saveBorder="#BFE5D2" if is_saved else "#D6D4CD",
                   open="true" if st.session_state.get("jobs_open") else "false",
                   peopleNote=c.alumni_note,
                   aboutTop=paras[:split_at(paras)], aboutRest=paras[split_at(paras):], noAbout=not paras,
                   aboutNote="From the web page we found. Open the posting for the employer's full text." if str(job["id"]).startswith("web:") else "")

    tabs = [{"id": key, "label": f"{name} · {len(lists[key])}", "selected": "true" if key == tab else "false", "style": TAB_ON if key == tab else TAB_OFF}
            for key, name in (("week", "This week"), ("saved", "Saved"), ("all", "All roles"))]
    chips = c.goals.get("industries", []) + c.goals.get("functions", []) + c.goals.get("locations", [])
    empty = ""
    if not rows:
        empty = ("No saved roles yet. Save a role from This week or All roles and it appears here, and in your tracker."
                 if tab == "saved" else "No roles match yet. The list refreshes every day.")
    more = f"Show more roles · {len(rows) - len(visible)} left" if len(rows) > len(visible) else ""
    html = ui.render("jobs", header=app_header(c, "jobs"), kicker=kicker, tabs=tabs, chips=chips, noChips=not chips,
                     jobs=cards, sel=sel, empty=empty, more=more)
    ui.screen(html, key="jobs", on_event=lambda e: handle(c, e))


def handle(c, event):
    act, arg = event.get("act"), event.get("arg")
    if act == "nav":
        ui.nav(arg)
    elif act == "tab":
        st.session_state["jobs_tab"] = arg
        st.session_state["jobs_shown"] = PAGE
        st.session_state.pop("jobs_sel", None)
        st.session_state["jobs_open"] = False
    elif act and act.startswith("pick:"):
        job_id = act.split(":", 1)[1]
        st.session_state["jobs_sel"] = job_id
        st.session_state["jobs_open"] = True  # opens the detail sheet on small screens
        mark_reviewed(c, job_id)
    elif act == "close":
        st.session_state["jobs_open"] = False
    elif act == "more":
        st.session_state["jobs_shown"] = st.session_state.get("jobs_shown", PAGE) + PAGE
    elif act == "save" and arg:
        if arg not in c.saved:
            save_status(c.student, arg, "Saved")
        mark_reviewed(c, arg)
    elif act == "tailor" and arg:
        st.session_state["polish_job"] = arg
        mark_reviewed(c, arg)
        ui.nav("resume")
    elif act == "person" and arg:
        st.session_state["people_sel"] = arg
        ui.nav("people")
    elif act == "edit_goals":
        ui.nav("goals", **{"from": "settings"})
