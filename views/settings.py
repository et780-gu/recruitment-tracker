"""Settings (journey screen 10): profile, goals, résumés, notifications, privacy and data."""
import json

import streamlit as st

from services.plan import HOURS
from storage import applications, contacts, delete_user, end_session, save_profile, update_email
from views import ui
from views.chrome import app_header
from views.context import ctx, sign_out
from views.register import EMAIL, PROGRAMS

NOTES = [("weekly", "Weekly plan", "Email every Monday at 7:00 AM with your plan for the week"),
         ("matches", "New strong matches", "A short daily email when a strong-fit role appears"),
         ("deadlines", "Deadline reminders", "3 days before a confirmed deadline on a saved role"),
         ("nudges", "Follow-up nudges", "When someone hasn’t replied after 4 days")]
DEFAULT_NOTES = {"weekly": True, "matches": True, "deadlines": True, "nudges": False}


def render():
    c = ctx()
    profile = c.profile or {}
    g = c.goals
    join = lambda a: ", ".join(a) if a else "Any"
    goals = [{"k": "Coffee chats per week", "v": g["chats"]}, {"k": "Roles per week", "v": g["roles"]},
             {"k": "Time each week", "v": f"{g['hours']} hours"}, {"k": "Industries", "v": join(g.get("industries", []))},
             {"k": "Role functions", "v": join(g.get("functions", []))}, {"k": "Locations", "v": join(g.get("locations", []))},
             {"k": "Visa sponsorship needed", "v": g["sponsorship"]}, {"k": "Suggest first", "v": g["contact_first"]}]
    notes_state = dict(DEFAULT_NOTES, **(profile.get("notifications") or {}))
    notes = [{"t": t, "d": d, "on": notes_state[key], "toggle": f"notify:{key}"} for key, t, d in NOTES]
    resume = c.resume or {}
    base = None
    if resume:
        base = {"kind": resume.get("kind", "TXT")[:4], "updated": resume.get("uploaded", ""), "text": resume.get("text", ""),
                "file": "base-resume.txt"}
    versions = [{"id": job_id, "mono": (v.get("company") or "?")[:1].upper(), "title": f'{v.get("company") or "Role"} · {v["title"]}',
                 "meta": f'{len(v["accepted"])} of {v["total"]} suggestions applied · saved {v.get("saved", "")}'}
                for job_id, v in (profile.get("tailored") or {}).items()]
    msg, color = st.session_state.pop("settings_msg", ("", "#14694A"))
    p = {"name": profile.get("name", ""), "email": c.email or "", "programs": [{"v": v, "on": v == profile.get("program", "MBA")} for v in PROGRAMS],
         "intern": profile.get("goal", "internship") == "internship", "fulltime": profile.get("goal") == "fulltime", "msg": msg, "msgColor": color}
    export = {"account": {"email": c.email}, "profile": {k: v for k, v in profile.items()}, "tracker": applications(c.student),
              "outreach": contacts(c.student)}
    confirm = st.session_state.get("confirm_delete", False)
    html = ui.render("settings", header=app_header(c, "settings"), p=p, goals=goals, notes=notes, base=base, noBase=not base,
                     versions=versions, data=json.dumps(export, indent=2, ensure_ascii=False), confirmDelete=confirm, askDelete=not confirm)
    ui.screen(html, key="settings", on_event=lambda e: handle(c, e))


def handle(c, event):
    act, arg, f = event.get("act"), event.get("arg"), event.get("fields") or {}
    profile = dict(c.profile or {})
    if act == "nav":
        ui.nav(arg)
    elif act == "edit_goals":
        ui.nav("goals", **{"from": "settings"})
    elif act == "save_profile":
        name, email = (f.get("name") or "").strip(), (f.get("email") or "").strip()
        if not name:
            st.session_state["settings_msg"] = ("Enter your full name.", "#A83A24")
            return
        if not EMAIL.match(email):
            st.session_state["settings_msg"] = ("Enter a valid school email.", "#A83A24")
            return
        try:
            update_email(c.uid, email)
        except ValueError as error:
            st.session_state["settings_msg"] = (str(error), "#A83A24")
            return
        profile.update(name=name, program=f.get("program") if f.get("program") in PROGRAMS else profile.get("program", "MBA"),
                       goal=f.get("goal") if f.get("goal") in ("internship", "fulltime") else profile.get("goal", "internship"))
        save_profile(c.student, profile)
        st.session_state["settings_msg"] = ("Saved.", "#14694A")
    elif act and act.startswith("notify:"):
        key = act.split(":", 1)[1]
        profile["notifications"] = dict(DEFAULT_NOTES, **(profile.get("notifications") or {}), **{key: bool(event.get("checked"))})
        save_profile(c.student, profile)
    elif act == "open_version" and arg:
        st.session_state["polish_job"] = arg
        st.session_state.get("polish_state", {}).pop(arg, None)
        ui.nav("resume")
    elif act == "delete_version" and arg:
        profile["tailored"] = {k: v for k, v in (profile.get("tailored") or {}).items() if k != arg}
        save_profile(c.student, profile)
        st.session_state.get("polish_state", {}).pop(arg, None)
    elif act == "delete":
        st.session_state["confirm_delete"] = True
    elif act == "delete_no":
        st.session_state["confirm_delete"] = False
    elif act == "delete_yes":
        delete_user(c.uid)
        st.session_state.pop("confirm_delete", None)
        sign_out()
        ui.nav("landing")
    elif act == "signout":
        end_session(st.session_state.get("token"))
        sign_out()
        ui.nav("landing")
