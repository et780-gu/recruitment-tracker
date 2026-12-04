"""Dashboard: weekly checklist, progress, roles for the week, people to contact, résumé polisher."""
from datetime import date, datetime
from html import escape

import streamlit as st

from services.employer_names import display_employer
from services.plan import MESSAGE_KIND, NEXT_ACTION, STAGES, STAGE_NAMES, message, weekly_plan
from services.presentation import FIT_CLASS, badges, kicker, logo_tile, person_line
from storage import save_contact, save_status, set_task, tasks_done
from views.context import ctx, first_name, go, pipeline, stage_of, weekly_roles


def render():
    c = ctx()
    profile = c.profile or {}
    if not profile.get("onboarded"):
        st.title("Welcome")
        st.write("Set up this demo student in four short steps: profile, base résumé, goals and a first weekly plan.")
        if st.button("Get started", type="primary"):
            st.session_state.onboard_step = 0
            go("onboarding")
        return

    today = date.today()
    hour = datetime.now().hour
    greeting = "Good morning" if hour < 12 else "Good afternoon" if hour < 18 else "Good evening"
    top, metrics = st.columns([1.2, 2], vertical_alignment="bottom")
    with top:
        monday = date.fromisoformat(c.week)
        kicker(f"{today:%A, %b} {today.day} · week of {monday:%b} {monday.day}")
        st.title(f"{greeting}, {first_name(c)}")
    booked = sum(info["stage"] in ("booked", "met") for info in c.contacts.values())
    with metrics, st.container(key="row-metrics"):
        m1, m2, m3 = st.columns(3)
        m1.metric("Coffee chats booked", f"{booked} / {c.goals['chats']}", border=True)
        m2.metric("Roles saved", f"{len(c.saved)} / {c.goals['roles']}", border=True)
        m3.metric("Applied", sum(s == "Applied" for s in c.saved.values()), border=True)

    roles = weekly_roles(c)
    people = pipeline(c)
    main, side = st.columns([3, 2], gap="large")

    with main:
        with st.container(border=True, key="card-week"):
            done = tasks_done(c.student, c.week)
            names = [f'{p["name"]} ({p["company"]})' for p in people if stage_of(p["name"], c) == "suggested"][: c.goals["chats"]]
            tasks = weekly_plan(c.goals, roles[0][0]["title"] if roles else None, names)
            head, count = st.columns([3, 1])
            head.subheader("This week")
            count.caption(f"{sum(t['id'] in done for t in tasks)} of {len(tasks)} done")
            for task in tasks:
                with st.container(key=f"row-task-{task['id']}"):
                    box, text, action = st.columns([0.4, 5, 1.4], vertical_alignment="center")
                checked = box.checkbox(task["title"], value=task["id"] in done, key=f"task-{c.student}-{c.week}-{task['id']}", label_visibility="collapsed")
                if checked != (task["id"] in done):
                    set_task(c.student, c.week, task["id"], checked)
                    st.rerun()
                title = f"~~{escape(task['title'])}~~" if checked else f"**{escape(task['title'])}**"
                text.markdown(f'<span class="task-day">{task["day"].upper()}</span> &nbsp; {title}  \n<small>{escape(task["detail"])}</small>', unsafe_allow_html=True)
                if not checked and task["page"] in ("resume", "people"):
                    if action.button("Open", key=f"open-{task['id']}", use_container_width=True):
                        go(task["page"])

        with st.container(border=True, key="card-roles"):
            head, link = st.columns([3, 1])
            head.subheader("Roles for you this week")
            if link.button(f"See all {len(roles)}", key="see-all", use_container_width=True):
                go("jobs")
            if not roles:
                st.info("No roles yet. Open Jobs to refresh the inventory.")
            for job, label, why in roles[:4]:
                info, actions = st.columns([3.2, 1.3], vertical_alignment="center")
                with info:
                    company = display_employer(job)
                    st.markdown(f'<div class="role-head">{logo_tile(company)}<div><div class="role-title">{escape(job["title"])}</div>'
                                f'<div class="role-company">{escape("Employer: check posting" if company == "Not stated" else company)} · {escape(job.get("location") or "Not stated")}</div></div></div>',
                                unsafe_allow_html=True)
                    good = [text for ok, text in why if ok]
                    badges((label, FIT_CLASS[label]), ("Sponsorship: " + job.get("sponsorship", "Not stated"), ""),
                           ("Deadline: " + job.get("deadline", "Not stated"), ""))
                    if good:
                        st.caption("Why: " + "; ".join(good[:2]))
                with actions:
                    saved = job["id"] in c.saved
                    if st.button("Saved ✓" if saved else "Save", key=f"dash-save-{job['id']}", disabled=saved, use_container_width=True):
                        save_status(c.student, job["id"], "Saved")
                        st.toast("Saved to your tracker")
                        st.rerun()
                    if st.button("Tailor résumé", key=f"dash-tailor-{job['id']}", use_container_width=True):
                        st.session_state[f"polish-job-{c.student}"] = job["id"]
                        go("resume")

    with side:
        with st.container(border=True, key="card-people"):
            head, note = st.columns([3, 1.3])
            head.subheader("People to reach out to")
            note.caption("Fictional records")
            active = [p for p in people if stage_of(p["name"], c) in ("suggested", "sent", "replied")][:3]
            if not active:
                st.caption("Everyone this week has been contacted. New suggestions arrive Monday.")
            else:
                choice = st.radio("Person", [p["name"] for p in active], key=f"dash-person-{c.student}", label_visibility="collapsed",
                                  format_func=lambda n: f"{n} · {next(p['company'] for p in active if p['name'] == n)} · {STAGE_NAMES[stage_of(n, c)]}")
                person = next(p for p in active if p["name"] == choice)
                stage = stage_of(person["name"], c)
                st.caption(f"Why {person['name'].split()[0]}: works at {person['company']}, "
                           + ("an employer with a role on your list this week." if any(display_employer(j).casefold() == person['company'].casefold() for j, _, _ in weekly_roles(c)) else "a school alum in your network."))
                text = message(stage, person["name"], person["company"], profile.get("name", ""), profile.get("school", "my school"),
                               (c.goals["interests"] or ["MBA"])[0], "internships" if profile.get("goal") != "fulltime" else "full-time roles")
                kicker(f"{MESSAGE_KIND[stage]} · {len(text)} / 300 characters")
                st.code(text, language=None, wrap_lines=True)
                st.caption("Use the copy icon on the message. You send every message yourself; this is a fictional profile, so no request is sent.")
                if st.button(NEXT_ACTION[stage], key=f"advance-{person['name']}", use_container_width=True):
                    save_contact(c.student, person["name"], STAGES[STAGES.index(stage) + 1])
                    st.toast(f"{person['name']} moved to {STAGE_NAMES[STAGES[STAGES.index(stage) + 1]]}")
                    st.rerun()

        with st.container(key="dark-polisher"):
            st.subheader("Résumé polisher")
            target = roles[0][0]["title"] if roles else None
            st.caption(f"Tailor your base résumé for {target}." if target else "Save a role to tailor your résumé for it.")
            st.markdown(f"**Base résumé:** {escape(c.active_name or 'Not uploaded yet')}")
            if st.button("Open the polisher", type="primary", use_container_width=True, key="open-polisher"):
                if roles:
                    st.session_state[f"polish-job-{c.student}"] = roles[0][0]["id"]
                go("resume")
