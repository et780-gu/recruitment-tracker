"""Register (journey screen 1) and Sign in. Passwords are stored only as salted hashes (see storage.py)."""
import re

import streamlit as st

from storage import create_user, get_profile, new_session, save_profile, student_id, verify_user
from views.context import ctx, go, sign_in
from views.onboarding import next_step

PROGRAMS = ["MBA", "MS Finance", "MS Business Analytics", "Other master's"]
GRADS = ["May 2027", "Dec 2027", "May 2028"]
GOALS = {"internship": "Summer internship", "fulltime": "Full-time role"}
GOAL_NOTES = {"internship": "Summer 2027", "fulltime": "Coming soon"}
OPEN_GOALS = {"internship"}  # full-time recruiting is shown but not selectable yet
STEPS = ["Create your account", "Upload your base résumé", "Set your goals and targets", "Get your first weekly plan"]
EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

CSS = """
<style>
[data-testid="stHeader"], [data-testid="stToolbar"] { display: none !important; }
.block-container { max-width: none !important; padding: 0 !important; }
.block-container [data-testid="stVerticalBlock"]:has(> div .st-key-rg) { gap: 0 !important; }
[data-testid="stElementContainer"]:has(style) { display: none; }
.st-key-rg [data-testid="stHorizontalBlock"]:has(.st-key-rg-left) { gap: 0 !important; }
.st-key-rg-left { background: var(--ink); color: #fff; min-height: 100vh; padding: 48px clamp(28px, 5vw, 72px); box-sizing: border-box;
  background-image: linear-gradient(rgba(255,255,255,.045) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,.045) 1px, transparent 1px);
  background-size: 64px 64px; justify-content: space-between; gap: 48px !important; }
.st-key-rg-left [data-testid="stMarkdownContainer"] p { margin: 0; }
.rg-brand { display: flex; align-items: center; gap: 10px; color: #fff; font-family: var(--display); font-weight: 600; font-size: 17px; }
.rg-brand span { width: 30px; height: 30px; border-radius: 8px; background: var(--signal); display: inline-flex; align-items: center; justify-content: center; }
.rg-copy h1 { margin: 0; padding: 0 !important; font-family: var(--display); font-weight: 600; font-size: clamp(40px, 4.4vw, 60px) !important; line-height: 1 !important; letter-spacing: -.035em; max-width: 560px; color: #fff; }
.rg-copy h1 a, .rg-copy [data-testid="stHeaderActionElements"] { display: none !important; }
.rg-copy .rg-lead { margin-top: 24px !important; font-size: 17px; line-height: 1.6; color: var(--on-dark-muted); max-width: 480px; }
.rg-steps { margin: 0 !important; padding: 24px 0 0 !important; list-style: none; display: flex; flex-direction: column; gap: 2px; border-top: 1px solid rgba(255,255,255,.12); }
.rg-steps li { display: flex; gap: 16px; align-items: center; padding: 10px 0; margin: 0 !important; color: var(--on-dark-muted); font-size: 15px; }
.rg-steps li i { font-style: normal; font-family: var(--mono); font-size: 12px; width: 28px; height: 28px; border-radius: 99px; display: inline-flex; align-items: center; justify-content: center; border: 1px solid rgba(255,255,255,.24); box-sizing: border-box; flex: none; }
.rg-steps li.on { color: #fff; font-weight: 600; }
.rg-steps li.on i { background: var(--on-dark); border-color: var(--on-dark); color: var(--ink); }

.st-key-rg-right { min-height: 100vh; padding: 48px clamp(24px, 5vw, 96px); box-sizing: border-box; justify-content: center; align-items: center; }
.st-key-rg-form { width: 100%; max-width: 480px; gap: 14px !important; }
.st-key-rg-form [data-testid="stForm"] { border: 0; padding: 0; }
.rg-head { margin-bottom: 10px; }
.rg-head .kicker { margin: 0; }
.rg-head h2 { margin: 8px 0 0; padding: 0 !important; font-family: var(--display); font-weight: 600; font-size: 32px !important; letter-spacing: -.025em; }
.rg-head h2 a, .rg-head [data-testid="stHeaderActionElements"] { display: none !important; }
.rg-sso { width: 100%; height: 48px; border-radius: 10px; border: 1px solid var(--line); background: #fff; font: inherit; font-size: 15px; font-weight: 500;
  display: flex; align-items: center; justify-content: center; gap: 10px; color: var(--muted); cursor: not-allowed; }
.rg-or { display: flex; align-items: center; gap: 12px; font-size: 12px; color: var(--muted); margin: 4px 0; }
.rg-or::before, .rg-or::after { content: ""; flex: 1; height: 1px; background: var(--line); }
.st-key-rg-form [data-testid="stTextInput"] input { height: 46px; font-size: 15px; }
.st-key-rg-form [data-baseweb="input"] { border-radius: 10px; background: #fff; border-color: var(--line); }
.st-key-rg-form [data-testid="stSelectbox"] [role="group"] { height: 48px; min-height: 48px; box-sizing: border-box; display: flex; align-items: center;
  border-radius: 10px; background: #fff; border-color: var(--line); }
.st-key-rg-form [data-testid="stSelectbox"] input { height: 100%; padding-top: 0; padding-bottom: 0; margin: 0; font-size: 15px; line-height: normal; }
.st-key-rg-form label p { font-size: 13px !important; font-weight: 500; color: var(--ink); }
.st-key-rg-form [data-testid="stElementContainer"]:has([data-testid="stRadio"]), .st-key-rg-form [data-testid="stRadio"] { width: 100% !important; }
.st-key-rg-form [data-testid="stRadioGroup"] { display: grid !important; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; width: 100%; }
.st-key-rg-form [data-testid="stRadioGroup"] > div { margin: 0; padding: 14px; border-radius: 12px; border: 1px solid var(--line); background: #fff; }
.st-key-rg-form [data-testid="stRadioGroup"] > div[data-selected="true"] { border: 1.5px solid var(--signal); background: var(--signal-wash); }
.st-key-rg-form [data-testid="stRadioGroup"] > div:nth-child(2) { background: var(--stone); border-color: var(--line); opacity: .6; pointer-events: none; cursor: not-allowed; }
.st-key-rg-form [data-testid="stElementContainer"]:has([data-testid="stRadio"]) { cursor: default; }
.st-key-rg-form [data-testid="stRadioOption"] p { font-weight: 600 !important; font-size: 14px !important; }
.st-key-rg-form [data-testid="stRadioCaption"] p { font-size: 13px !important; color: var(--secondary) !important; }
.st-key-rg-form [data-testid="stElementContainer"]:has([data-testid="stFormSubmitButton"]), .st-key-rg-form [data-testid="stFormSubmitButton"] { width: 100% !important; }
.st-key-rg-form [data-testid="stFormSubmitButton"] button { width: 100%; height: 50px; border-radius: 10px; background: var(--ink) !important; border-color: var(--ink) !important; margin-top: 4px; }
.st-key-rg-form [data-testid="stFormSubmitButton"] button p { color: #fff !important; font-weight: 600; font-size: 15px; }
.st-key-rg-form [data-testid="stFormSubmitButton"] button:hover { background: #22252d !important; }
.rg-hint { font-size: 12px; color: var(--muted); margin-top: -10px; }
.rg-demo { font-size: 12px; line-height: 1.5; color: var(--muted); background: var(--stone); border-radius: 8px; padding: 8px 12px; }
.st-key-rg-signin { flex-direction: row !important; justify-content: center; align-items: center; gap: 4px !important; font-size: 12px; color: var(--muted); }
.st-key-rg-signin > div { width: auto !important; }
.st-key-rg-signin [data-testid="stMarkdownContainer"] p { font-size: 12px !important; color: var(--muted); margin: 0; }
.st-key-rg-signin [data-testid="stPageLink"] a { padding: 0; min-height: 0; background: none !important; }
.st-key-rg-signin [data-testid="stPageLink"] a p { color: var(--signal) !important; font-size: 12px !important; font-weight: 500; }
@media (max-width: 860px) {
  .st-key-rg [data-testid="stHorizontalBlock"]:has(.st-key-rg-left) { flex-direction: column; }
  .st-key-rg [data-testid="stHorizontalBlock"]:has(.st-key-rg-left) > [data-testid="stColumn"] { flex: 1 1 auto; width: 100%; min-width: 0; }
  .st-key-rg-left, .st-key-rg-right { min-height: 0; padding: 28px clamp(16px, 4vw, 34px); }
  .st-key-rg-left { gap: 18px !important; }
  .rg-copy h1 { font-size: clamp(28px, 6vw, 44px) !important; }
  .rg-copy .rg-lead { font-size: 15px; margin-top: 12px !important; }
  .rg-steps { display: none; }
  .st-key-rg-form [data-testid="stTextInput"] input, .st-key-rg-form [data-testid="stSelectbox"] input { font-size: 16px; }
}
@media (max-width: 375px) {
  .st-key-rg-form [data-testid="stRadioGroup"] { grid-template-columns: minmax(0, 1fr); }
}
</style>
"""

MARK = ('<svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="#fff" stroke-width="1.8" aria-hidden="true">'
        '<path d="M2 4h12M2 8h8M2 12h5"/></svg>')
MAIL = ('<svg width="18" height="18" viewBox="0 0 18 18" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true">'
        '<rect x="2" y="4" width="14" height="10" rx="2"/><path d="M2.5 5l6.5 5 6.5-5"/></svg>')


def school_from(email):
    domain = email.split("@")[-1].lower()
    return "Georgetown McDonough" if domain.endswith("georgetown.edu") else "my school"


def left_panel(step_on=0, title="Recruiting, planned around your week.",
               lead="Tell us your goals once. Each week you get a short list of people to contact, roles worth applying to and résumé edits for each one."):
    steps = "".join(f'<li class="{"on" if i == step_on else ""}"><i>{i + 1}</i>{s}</li>' for i, s in enumerate(STEPS))
    st.markdown(f'<div class="rg-brand"><span>{MARK}</span>Internship Assistant</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="rg-copy"><h1>{title}</h1><p class="rg-lead">{lead}</p></div>', unsafe_allow_html=True)
    st.markdown(f'<ol class="rg-steps">{steps}</ol>', unsafe_allow_html=True)


def finish(uid):
    token = new_session(uid)
    sign_in(uid, token)
    return token


def render():
    c = ctx()
    pages = st.session_state["pages"]
    if c.uid:  # already signed in: carry on where they left off
        go("dashboard" if (c.profile or {}).get("onboarded") else next_step(c.profile))
    st.markdown(CSS, unsafe_allow_html=True)

    with st.container(key="rg"):
        left, right = st.columns([1, 1.08], gap=None)
        with left, st.container(key="rg-left"):
            left_panel()

        with right, st.container(key="rg-right"), st.container(key="rg-form"):
            st.markdown('<div class="rg-head"><div class="kicker">Step 1 of 4</div><h2>Create your account</h2></div>', unsafe_allow_html=True)
            st.markdown(f'<button class="rg-sso" type="button" disabled title="School sign-in is not connected in this prototype">{MAIL}'
                        'Continue with school SSO · coming soon</button><div class="rg-or">or with email</div>',
                        unsafe_allow_html=True)
            with st.form("register", border=False):
                name = st.text_input("Full name", placeholder="Alex Rivera")
                email = st.text_input("School email", placeholder="alex.rivera@school.edu")
                a, b = st.columns(2)
                program = a.selectbox("Program", PROGRAMS)
                grad = b.selectbox("Graduation", GRADS)
                goal = st.radio("Recruiting for", list(GOALS), format_func=GOALS.get, captions=[GOAL_NOTES[g] for g in GOALS])
                goal = goal if goal in OPEN_GOALS else "internship"
                password = st.text_input("Password", type="password")
                st.markdown('<div class="rg-hint">At least 12 characters</div>', unsafe_allow_html=True)
                if st.form_submit_button("Create account", type="primary"):
                    if not name.strip():
                        st.error("Enter your full name.")
                    elif not EMAIL.match(email.strip()):
                        st.error("Enter a valid school email.")
                    elif len(password) < 12:
                        st.error("Use a password with at least 12 characters.")
                    else:
                        try:
                            uid = create_user(email, password)
                        except ValueError as error:
                            st.error(str(error))
                        else:
                            finish(uid)
                            save_profile(student_id(uid), {"name": name.strip(), "program": program, "grad": grad, "goal": goal,
                                                           "school": school_from(email.strip())})
                            go("upload")
            with st.container(key="rg-signin", horizontal=True, horizontal_alignment="center", vertical_alignment="center"):
                st.markdown("Already have an account?")
                st.page_link(pages["signin"], label="Sign in")


def render_signin():
    c = ctx()
    pages = st.session_state["pages"]
    if c.uid:
        go("dashboard" if (c.profile or {}).get("onboarded") else next_step(c.profile))
    st.markdown(CSS, unsafe_allow_html=True)
    with st.container(key="rg"):
        left, right = st.columns([1, 1.08], gap=None)
        with left, st.container(key="rg-left"):
            left_panel(step_on=-1, title="Welcome back.",
                       lead="Sign in to pick up this week’s plan: your checklist, the people to contact and the roles worth applying to.")
        with right, st.container(key="rg-right"), st.container(key="rg-form"):
            st.markdown('<div class="rg-head"><div class="kicker">Your account</div><h2>Sign in</h2></div>', unsafe_allow_html=True)
            with st.form("signin", border=False):
                email = st.text_input("School email", placeholder="alex.rivera@school.edu")
                password = st.text_input("Password", type="password")
                if st.form_submit_button("Sign in", type="primary"):
                    uid = verify_user(email, password)
                    if not uid:
                        st.error("That email and password don’t match an account.")
                    else:
                        finish(uid)
                        profile = get_profile(student_id(uid)) or {}
                        go("dashboard" if profile.get("onboarded") else next_step(profile))
            with st.container(key="rg-signin", horizontal=True, horizontal_alignment="center", vertical_alignment="center"):
                st.markdown("New here?")
                st.page_link(pages["register"], label="Create an account")
