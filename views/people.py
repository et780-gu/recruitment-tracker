"""People (journey screen 8): outreach pipeline of fictional alumni with drafted messages and notes."""
from datetime import date

import streamlit as st

from services.employer_names import display_employer
from services.plan import MESSAGE_KIND, STAGE_NAMES, STAGES, message
from storage import save_contact, save_profile
from views import ui
from views.chrome import app_header
from views.context import ctx, pipeline, stage_of, weekly_roles
from views.dashboard import linkedin_search
from views.shared import school_of, student_focus

PRIMARY = {"suggested": "Copy message", "sent": "Copy follow-up", "replied": "Copy reply", "booked": "Copy questions", "met": "Copy message"}
SECONDARY = {"suggested": "Mark note sent", "sent": "Mark as replied", "replied": "Mark chat booked", "booked": "Mark as met"}
META = {"suggested": "Suggested this week", "sent": "Note sent · follow up in 4 days", "replied": "Replied", "booked": "Chat booked",
        "met": "Met · thank-you due"}
HISTORY = {"suggested": "Suggested for this week", "sent": "Connection note sent", "replied": "Replied", "booked": "Chat booked", "met": "Coffee chat"}


def stamp():
    d = date.today()
    return f"{d:%b} {d.day}".upper()


def history_of(c, name):
    return ((c.profile or {}).get("contact_history") or {}).get(name, [])


def log(c, name, stage):
    profile = dict(c.profile or {})
    history = dict(profile.get("contact_history") or {})
    history[name] = [{"d": stamp(), "t": HISTORY[stage]}] + list(history.get(name, []))[:9]
    profile["contact_history"] = history
    save_profile(c.student, profile)
    c.profile = profile


def render():
    c = ctx()
    extra = (c.profile or {}).get("extra_people", 0)
    people = pipeline(c)
    if extra:
        from views.context import suggested_people
        names = {p["name"] for p in people}
        people += [p for p in suggested_people(c) if p["name"] not in names][:extra]
    roles = weekly_roles(c)
    wanted = st.session_state.get("people_sel")
    if wanted and wanted not in [p["name"] for p in people]:  # opened from Jobs or Today's list
        people += [p for p in c.alumni if p["name"] == wanted]

    selected = st.session_state.get("people_sel")
    if selected not in [p["name"] for p in people]:
        selected = people[0]["name"] if people else None

    cols = []
    for stage in STAGES:
        members = [p for p in people if stage_of(p["name"], c) == stage]
        rows = []
        for p in members:
            on = p["name"] == selected
            hist = history_of(c, p["name"])
            meta = META[stage] if stage == "suggested" or not hist else f"{HISTORY[stage]} {hist[0]['d'].title()}"
            rows.append(dict(ini="".join(x[0] for x in p["name"].split()[:2]), name=p["name"], company=p["company"], meta=meta,
                             border="1.5px solid #2B4CFF" if on else "1px solid #E3E1DB",
                             shadow="0 6px 18px rgba(43,76,255,0.14)" if on else "none", pick=f"pick:{p['name']}"))
        cols.append({"name": STAGE_NAMES[stage], "count": len(rows), "people": rows})

    sel = None
    if selected:
        person = next(p for p in people if p["name"] == selected)
        stage = stage_of(selected, c)
        school = school_of(c)
        focus, goal = student_focus(c)
        matching = sum(display_employer(job).casefold() == person["company"].casefold() for job, _, _ in roles)
        why = (f"{person['company']} has {matching} of your roles this week, so {person['name'].split()[0]} can tell you how the team hires."
               if matching else (f"{person.get('relation') or 'A contact'} at {person['company']}, in a role close to your targets." if person.get("real")
                                 else f"A fictional alum in a role close to your targets at {person['company']}."))
        msg = message(stage, person["name"], person["company"], (c.profile or {}).get("name", ""), school, focus, goal)
        hist = history_of(c, selected) or [{"d": stamp(), "t": HISTORY["suggested"]}]
        sel = dict(name=selected, first=selected.split()[0], ini="".join(x[0] for x in selected.split()[:2]), title=person.get("role", "Alum"),
                   company=person["company"], cls=person.get("cls", ""), stage=STAGE_NAMES[stage],
                   roles=f"{matching} matching role{'s' if matching != 1 else ''}" if matching else "No matching roles yet", why=why,
                   kind=MESSAGE_KIND[stage].upper(), counter=f"{len(msg)} / 300" if stage in ("suggested", "sent") else "",
                   msg=msg, primary=PRIMARY[stage], secondary=SECONDARY.get(stage, ""),
                   linkedin=(person.get("url") or linkedin_search(person["company"], school)) if stage == "suggested" else "",
                   history=hist, notes=c.contacts.get(selected, {}).get("notes", ""), back=stage != "suggested")

    booked = sum(info["stage"] in ("booked", "met") for info in c.contacts.values())
    goal_chats = max(c.goals["chats"], 1)
    kicker = "PEOPLE AT YOUR TARGET EMPLOYERS · FROM LINKEDIN" if c.alumni_real else "ALUMNI FROM YOUR SCHOOL · FICTIONAL RECORDS"
    html = ui.render("people", header=app_header(c, "people"), kicker=kicker, cols=cols, sel=sel, chats=f"{booked} / {c.goals['chats']}",
                     chatsPct=f"{min(100, round(100 * booked / goal_chats))}%")
    ui.screen(html, key="people", on_event=lambda e: handle(c, e))


def handle(c, event):
    act, arg, fields = event.get("act"), event.get("arg"), event.get("fields") or {}
    if act == "nav":
        ui.nav(arg)
    elif act and act.startswith("pick:"):
        st.session_state["people_sel"] = act.split(":", 1)[1]
    elif act == "advance" and arg:
        stage = stage_of(arg, c)
        if stage in STAGES[:-1]:
            new = STAGES[STAGES.index(stage) + 1]
            save_contact(c.student, arg, stage=new)
            log(c, arg, new)
    elif act == "back" and arg:
        stage = stage_of(arg, c)
        if stage in STAGES[1:]:
            save_contact(c.student, arg, stage=STAGES[STAGES.index(stage) - 1])
    elif act == "save_notes" and arg:
        save_contact(c.student, arg, notes=fields.get("notes", "")[:2000])
    elif act == "more":
        profile = dict(c.profile or {}, extra_people=(c.profile or {}).get("extra_people", 0) + 3)
        save_profile(c.student, profile)
