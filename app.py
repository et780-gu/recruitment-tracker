"""Internship Assistant: Streamlit entry point.

Screens live in views/. The landing page is first, then Register. Today's list (Discover) is public.
Everything else belongs to a signed-in student: onboarding (resume, goals, plan), then Dashboard, Jobs,
People, Resume, Tracker and Settings.
"""
import os
import sys
from pathlib import Path

import streamlit as st

# Streamlit re-reads this file on every run but keeps imported modules in memory. After a merge, a
# hosted app could run the new app.py against old copies of views/ and services/ (a TypeError on
# every page). When any project file has changed since the modules were loaded, drop them so the
# imports below load the current code together.
_ROOT = Path(__file__).resolve().parent
_stamp = max(f.stat().st_mtime for d in ("views", "services") for f in (_ROOT / d).rglob("*") if f.is_file())
_stamp = max(_stamp, *(f.stat().st_mtime for f in _ROOT.glob("*.py")))
# Also on the first run of a server process; skipped under Streamlit's test runner, where tests hold
# references to these modules on purpose.
if getattr(st, "_ia_code_stamp", None) != _stamp and "streamlit.testing.v1" not in sys.modules:
    for _name, _module in list(sys.modules.items()):
        # __path__ covers packages without an __init__.py (views/ and services/ are namespace packages).
        _places = [getattr(_module, "__file__", None) or ""] + list(getattr(_module, "__path__", None) or [])
        if any(_p and os.path.realpath(_p).startswith(str(_ROOT) + os.sep) for _p in _places) and _name != "__main__":
            del sys.modules[_name]
st._ia_code_stamp = _stamp

from services.presentation import apply_style
from views import (dashboard, discover, jobs, landing, onboarding, people, register, resume, settings, tracker)
from views.context import SIGNED_IN, build, go
from views.loading import Loader

st.set_page_config(page_title="Internship Assistant", page_icon="🎓", layout="wide")
apply_style()

PAGES = {
    "landing": st.Page(landing.render, title="Internship Assistant", url_path="home", default=True),
    "register": st.Page(register.render, title="Create your account", url_path="register"),
    "signin": st.Page(register.render_signin, title="Sign in", url_path="signin"),
    "today": st.Page(discover.render, title="Today's list", url_path="today"),
    "upload": st.Page(onboarding.render_upload, title="Upload your base resume", url_path="upload"),
    "goals": st.Page(onboarding.render_goals, title="Shape your recruiting week", url_path="goals"),
    "plan": st.Page(onboarding.render_plan, title="Your first week", url_path="plan"),
    "dashboard": st.Page(dashboard.render, title="Dashboard", url_path="dashboard"),
    "jobs": st.Page(jobs.render, title="Jobs", url_path="jobs"),
    "people": st.Page(people.render, title="People", url_path="people"),
    "resume": st.Page(resume.render, title="Resume", url_path="resume"),
    "tracker": st.Page(tracker.render, title="Tracker", url_path="tracker"),
    "settings": st.Page(settings.render, title="Settings", url_path="settings"),
}
st.session_state["pages"] = PAGES
current = st.navigation(list(PAGES.values()), position="hidden")
name = next(key for key, page in PAGES.items() if page.url_path == current.url_path)

if "_nav" in st.session_state:  # a click handler asked for another page
    target, params = st.session_state.pop("_nav")
    if target != name or params:
        go(target, **params)
if st.session_state.get("_open_page") in PAGES:  # deep link used by tests
    go(st.session_state.pop("_open_page"))

# Drawn only for real work (first visit, new listings, re-ranking), never for ordinary clicks or scrolling.
loader = Loader(active="ctx" not in st.session_state)
c = build(progress=loader)
if name in SIGNED_IN and not c.uid:
    go("signin")
if name in SIGNED_IN - {"upload", "goals", "plan", "settings"} and not (c.profile or {}).get("onboarded"):
    go(onboarding.next_step(c.profile))
loader.step(90, 4, "Drawing your page")
current.run()
loader.done()
