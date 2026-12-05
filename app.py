"""Internship Assistant: Streamlit entry point.

Pages live in views/. This file sets the theme, builds shared state, draws the
header and routes to the selected page.
"""
import streamlit as st

from services.presentation import BRAND, apply_style
from views import dashboard, jobs, landing, onboarding, people, register, resume, settings, tracker
from views.context import STUDENTS, build

st.set_page_config(page_title="Internship Assistant", page_icon="🎓", layout="wide")
apply_style()

PAGES = {
    "landing": st.Page(landing.render, title="Internship Assistant", url_path="home", default=True),
    "register": st.Page(register.render, title="Create your account", url_path="register"),
    "dashboard": st.Page(dashboard.render, title="Dashboard", url_path="dashboard"),
    "jobs": st.Page(jobs.render, title="Jobs", url_path="jobs"),
    "people": st.Page(people.render, title="People", url_path="people"),
    "resume": st.Page(resume.render, title="Résumé", url_path="resume"),
    "tracker": st.Page(tracker.render, title="Tracker", url_path="tracker"),
    "settings": st.Page(settings.render, title="Settings", url_path="settings"),
    "onboarding": st.Page(onboarding.render, title="Get started", url_path="get-started"),
}
st.session_state["pages"] = PAGES
# Keep the demo student when a page without the header (landing, register) runs.
st.session_state["demo_persona"] = st.session_state.get("demo_persona", STUDENTS[0])
current = st.navigation(list(PAGES.values()), position="hidden")
if st.session_state.get("_open_page") in PAGES:  # deep link used by tests
    st.switch_page(PAGES[st.session_state.pop("_open_page")])

ctx = build()
if current in (PAGES["landing"], PAGES["register"]):  # full-bleed pages draw their own header
    current.run()
    st.stop()

with st.container(key="app-header"):
    brand, nav, who = st.columns([1.5, 5, 1.6], vertical_alignment="center")
    brand.markdown(BRAND, unsafe_allow_html=True)
    with nav, st.container(key="app-nav"):
        links = st.columns(6, gap="small")
        for column, name in zip(links, ["dashboard", "jobs", "people", "resume", "tracker", "settings"]):
            column.page_link(PAGES[name], label=PAGES[name].title)
    who.selectbox("Demo student", STUDENTS, key="demo_persona", label_visibility="collapsed",
                  help="Switch between fictional demo students. Each keeps its own profile, plan and tracker.")

if current is not PAGES["onboarding"] and not (ctx.profile or {}).get("onboarded"):
    st.markdown('<div class="demo-note">This demo student hasn’t been set up yet. '
                'Their goals personalize the plan, the roles and the people below.</div>', unsafe_allow_html=True)
current.run()
