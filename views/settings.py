"""Settings: profile, goals, and clearing a demo student's data."""
import streamlit as st

from services.presentation import kicker
from storage import delete_student, save_profile
from views.context import ctx, go
from views.onboarding import GRADS, PROGRAMS, goals_editor


def render():
    c = ctx()
    profile = dict(c.profile or {})
    kicker(c.student + " · fictional demo student")
    st.title("Settings")
    if not profile:
        st.info("This demo student hasn't been set up yet.")
        if st.button("Get started", type="primary"):
            st.session_state.onboard_step = 0
            go("onboarding")
        return

    with st.container(border=True, key="card-profile"):
        st.subheader("Profile")
        with st.form("settings-profile"):
            name = st.text_input("Full name (fictional)", value=profile.get("name", ""))
            a, b = st.columns(2)
            program = a.selectbox("Program", PROGRAMS, index=PROGRAMS.index(profile.get("program", "MBA")))
            grad = b.selectbox("Graduation", GRADS, index=GRADS.index(profile.get("grad", "May 2027")))
            goal = st.radio("Recruiting for", ["Summer 2027 internship", "Full-time role"], horizontal=True,
                            index=0 if profile.get("goal", "internship") == "internship" else 1)
            if st.form_submit_button("Save profile", type="primary"):
                profile.update(name=name.strip() or profile.get("name", ""), program=program, grad=grad,
                               goal="internship" if goal.startswith("Summer") else "fulltime")
                save_profile(c.student, profile)
                st.toast("Profile saved")
                st.rerun()

    st.subheader("Goals and targets")
    st.caption("Changes apply to your plan and your ranked roles straight away.")
    goals = goals_editor(c.goals, "settings")
    if st.button("Save goals", type="primary"):
        profile["goals"] = goals
        save_profile(c.student, profile)
        st.toast("Goals saved")
        st.rerun()

    with st.container(border=True, key="card-privacy"):
        st.subheader("Data for this demo student")
        st.caption("Profiles, plans, outreach notes and applications are stored in this app's local database. Résumé files stay in your browser session only.")
        if st.checkbox("I understand this deletes this demo student's profile, plan, outreach and tracker"):
            if st.button("Delete this student's data"):
                delete_student(c.student)
                for key in [k for k in st.session_state if c.student in str(k)]:
                    del st.session_state[key]
                st.session_state.get("resumes", {}).pop(c.student, None)
                st.session_state.get("active_resumes", {}).pop(c.student, None)
                st.session_state.pop("_ranked", None)
                st.toast("Deleted")
                st.rerun()
