"""People: outreach pipeline with a message for each stage, and the fictional alumni directory."""
import streamlit as st

from demo_data import ALUMNI
from services.employer_names import display_employer
from services.plan import MESSAGE_KIND, NEXT_ACTION, STAGES, STAGE_NAMES, message
from services.presentation import badges, initials, kicker
from storage import save_contact
from views.context import ctx, pipeline, stage_of, weekly_roles


def render():
    c = ctx()
    profile = c.profile or {}
    kicker("Alumni from your school · fictional demo records")
    st.title("People")
    booked = sum(info["stage"] in ("booked", "met") for info in c.contacts.values())
    badges((f"Coffee chats booked this week: {booked} / {c.goals['chats']}", "positive"))

    view = st.segmented_control("View", ["Pipeline", "Directory"], default="Pipeline", key="people-view", label_visibility="collapsed") or "Pipeline"
    if view == "Directory":
        st.caption("All names and employer associations in this directory are fictional.")
        a, b = st.columns(2)
        company = a.selectbox("Company", ["All"] + sorted({p["company"] for p in ALUMNI}))
        query = b.text_input("Search by name").strip().casefold()
        rows = [p for p in ALUMNI if (company == "All" or p["company"] == company) and query in p["name"].casefold()]
        for person in rows:
            name, stage_col, action = st.columns([3, 1.2, 1.2], vertical_alignment="center")
            name.markdown(f"**{person['name']}** · {person['company']}")
            stage = stage_of(person["name"], c) if person["name"] in c.contacts else None
            stage_col.caption(STAGE_NAMES[stage] if stage else "Not in pipeline")
            if not stage and action.button("Add to pipeline", key="add-" + person["name"], use_container_width=True):
                save_contact(c.student, person["name"], "suggested")
                st.toast(person["name"] + " added to your pipeline")
                st.rerun()
        if not rows:
            st.info("No alumni match this search.")
        return

    people = pipeline(c)
    selected = st.session_state.get(f"person-{c.student}") or (people[0]["name"] if people else None)
    board, detail_col = st.columns([3.4, 1.4], gap="medium")
    with board:
        columns = st.columns(len(STAGES), gap="small")
        for column, stage in zip(columns, STAGES):
            group = [p for p in people if stage_of(p["name"], c) == stage]
            with column, st.container(border=True, key=f"card-col-{stage}"):
                st.markdown(f'<div class="col-head">{STAGE_NAMES[stage]}<span>{len(group)}</span></div>', unsafe_allow_html=True)
                for person in group:
                    marker = "● " if person["name"] == selected else ""
                    if st.button(f"{marker}{person['name']}\n{person['company']}", key=f"pick-{person['name']}", use_container_width=True):
                        st.session_state[f"person-{c.student}"] = person["name"]
                        st.rerun()
                if not group:
                    st.caption("Nobody here yet")

    with detail_col:
        person = next((p for p in people if p["name"] == selected), None)
        if not person:
            st.info("Add people from the Directory to start your pipeline.")
            return
        stage = stage_of(person["name"], c)
        with st.container(border=True, key="card-person"):
            st.markdown(f'<div class="person"><span class="initials">{initials(person["name"])}</span>'
                        f'<span><b>{person["name"]}</b><br><small>{person["company"]} · fictional record</small></span></div>', unsafe_allow_html=True)
            open_roles = sum(display_employer(j).casefold() == person["company"].casefold() for j, _, _ in c.ranked)
            badges((STAGE_NAMES[stage], "positive"), (f"{open_roles} open role{'s' if open_roles != 1 else ''} at {person['company']}", ""))
            on_list = any(display_employer(j).casefold() == person["company"].casefold() for j, _, _ in weekly_roles(c))
            st.caption("Why: " + ("their employer has a role on your list this week." if on_list else "a school alum at an employer in the inventory."))
            text = message(stage, person["name"], person["company"], profile.get("name", ""), profile.get("school", "my school"),
                           (c.goals["interests"] or ["MBA"])[0], "internships" if profile.get("goal") != "fulltime" else "full-time roles")
            kicker(MESSAGE_KIND[stage] + ("" if stage == "booked" else f" · {len(text)} / 300 characters"))
            st.code(text, language=None, wrap_lines=True)
            st.caption("Use the copy icon. You send every message yourself; no request is sent from this app.")
            if stage in NEXT_ACTION and st.button(NEXT_ACTION[stage], type="primary", use_container_width=True, key="advance-" + person["name"]):
                next_stage = STAGES[STAGES.index(stage) + 1]
                save_contact(c.student, person["name"], next_stage)
                st.toast(f"{person['name']} moved to {STAGE_NAMES[next_stage]}")
                st.rerun()
            notes = st.text_area("Your notes", value=c.contacts.get(person["name"], {}).get("notes", ""), key=f"notes-{c.student}-{person['name']}",
                                 placeholder="What did you learn? Who did they suggest you meet?")
            if st.button("Save notes", use_container_width=True, key="save-notes-" + person["name"]):
                save_contact(c.student, person["name"], stage, notes)
                st.toast("Notes saved")
                st.rerun()
