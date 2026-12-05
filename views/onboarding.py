"""Onboarding: profile, base résumé, goals, first weekly plan."""
from html import escape

import streamlit as st

from demo_data import SAMPLE_RESUME
from services.mba_search import FAMILIES
from services.plan import CONTACT_FIRST, HOURS, LOCATIONS, ROLE_COUNTS, SPONSORSHIP, fits_time, time_needed, weekly_plan
from services.presentation import badges, kicker
from services.resume_match import extract_text, skills_in
from storage import save_profile
from views.context import ctx, go, suggested_people, weekly_roles

STEPS = ["Profile", "Résumé", "Goals", "Plan"]
PROGRAMS = ["MBA", "MS Finance", "MS Business Analytics", "Other master's"]
GRADS = ["May 2027", "Dec 2027", "May 2028"]


def stepper(step):
    items = "".join(
        f'<li class="{"done" if i < step else "current" if i == step else ""}">{"✓ " if i < step else f"{i + 1} · "}{name}</li>'
        for i, name in enumerate(STEPS))
    st.markdown(f'<ol class="stepper" aria-label="Setup progress">{items}</ol>', unsafe_allow_html=True)


def goals_editor(goals, prefix):
    """Shared by onboarding and Settings. Returns the edited goals."""
    out = dict(goals)
    with st.container(border=True, key=f"card-{prefix}-rhythm"):
        st.subheader("Your weekly rhythm")
        st.caption("We never plan more than you choose here.")
        a, b = st.columns(2)
        out["chats"] = a.number_input("Coffee chats per week", 0, 10, goals["chats"], key=f"{prefix}-chats")
        out["roles"] = b.segmented_control("Roles to show per week", ROLE_COUNTS, default=goals["roles"], key=f"{prefix}-roles") or goals["roles"]
        out["hours"] = st.segmented_control("Time you can give recruiting each week (hours)", HOURS, default=goals["hours"], key=f"{prefix}-hours") or goals["hours"]
    with st.container(border=True, key=f"card-{prefix}-targets"):
        st.subheader("What you're targeting")
        st.caption("Pick up to three career interests. Strong matches outside them still appear.")
        picked = st.pills("Career interests", list(FAMILIES), selection_mode="multi", default=goals["interests"], key=f"{prefix}-interests")
        if len(picked) > 3:
            st.warning("Only your first three career interests are used.")
        out["interests"] = list(picked)[:3]
        out["locations"] = list(st.pills("Locations", list(LOCATIONS), selection_mode="multi", default=goals["locations"], key=f"{prefix}-locations"))
    with st.container(border=True, key=f"card-{prefix}-how"):
        st.subheader("Where and how")
        a, b = st.columns(2)
        out["sponsorship"] = a.segmented_control("Will you need visa sponsorship?", SPONSORSHIP, default=goals["sponsorship"], key=f"{prefix}-sponsorship",
                                                 help="Used only to sort roles, using the employer's own wording. Never shared.") or goals["sponsorship"]
        out["contact_first"] = b.segmented_control("Who should we suggest first?", CONTACT_FIRST, default=goals["contact_first"], key=f"{prefix}-contact") or goals["contact_first"]
    return out


def goals_summary(goals):
    with st.container(key="dark-goal-summary"):
        kicker("Your week, so far")
        a, b = st.columns(2)
        a.markdown(f'<div class="big-num">{goals["chats"]}</div><small>coffee chats</small>', unsafe_allow_html=True)
        b.markdown(f'<div class="big-num">{goals["roles"]}</div><small>roles to review</small>', unsafe_allow_html=True)
        st.markdown(f'**Interests:** {escape(", ".join(goals["interests"]) or "Any")}  \n'
                    f'**Locations:** {escape(", ".join(goals["locations"]) or "Any")}  \n'
                    f'**Time:** {goals["hours"]} hours a week')
        hours = max(1, round(time_needed(goals) / 60))
        if fits_time(goals):
            st.caption(f"This plan needs about {hours} hours. We allow about 45 minutes per coffee chat, including prep and a thank-you note.")
        else:
            st.caption(f"This plan needs about {hours} hours, more than the time you chose. Consider fewer chats or roles.")


def render():
    c = ctx()
    profile = dict(c.profile or {})
    step = st.session_state.setdefault("onboard_step", 0)
    kicker(f"Step {step + 1} of 4 · {c.student}")
    stepper(step)

    if step == 0:
        st.title("Set up your profile")
        st.caption("Demo app: use fictional details only. Nothing here is a real account.")
        with st.form("profile"):
            name = st.text_input("Full name (fictional)", value=profile.get("name", ""), placeholder="e.g. Alex Rivera")
            a, b = st.columns(2)
            program = a.selectbox("Program", PROGRAMS, index=PROGRAMS.index(profile.get("program", "MBA")))
            grad = b.selectbox("Graduation", GRADS, index=GRADS.index(profile.get("grad", "May 2027")))
            goal = st.radio("Recruiting for", ["Summer 2027 internship", "Full-time role"], horizontal=True,
                            index=0 if profile.get("goal", "internship") == "internship" else 1)
            if st.form_submit_button("Continue", type="primary"):
                if not name.strip():
                    st.error("Enter a fictional name to continue.")
                else:
                    profile.update(name=name.strip(), program=program, grad=grad, school=profile.get("school", "Georgetown McDonough"),
                                   goal="internship" if goal.startswith("Summer") else "fulltime")
                    save_profile(c.student, profile)
                    st.session_state.onboard_step = 1
                    st.rerun()

    elif step == 1:
        st.title("Upload your base résumé")
        st.caption("Use a fictional résumé (PDF, DOCX or TXT, up to 2 MB), or the sample. Files stay in this session and are never sent to an AI provider.")
        left, right = st.columns([1, 1.4], gap="large")
        with left:
            upload = st.file_uploader("Base résumé", type=["pdf", "docx", "txt"], key=f"onboard-upload-{c.student}")
            if upload is not None and upload.name not in c.personal:
                try:
                    text = extract_text(upload.name, upload.getvalue())
                except ValueError as error:
                    st.warning(str(error))
                except Exception:
                    st.warning("Could not read this file. Try a text-based PDF, DOCX or TXT.")
                else:
                    c.personal[upload.name] = {"data": upload.getvalue(), "skills": skills_in(text)}
                    c.active_resumes[c.student] = upload.name
                    st.rerun()
            if st.button("Use the sample résumé"):
                sample = "Fictional MBA sample.txt"
                c.personal[sample] = {"data": SAMPLE_RESUME.encode("utf-8"), "skills": skills_in(SAMPLE_RESUME)}
                c.active_resumes[c.student] = sample
                st.rerun()
        with right, st.container(border=True, key="card-found"):
            st.subheader("What we found")
            if c.active_name in c.personal:
                st.caption(f"From {c.active_name}")
                skills = sorted(c.personal[c.active_name]["skills"])
                if skills:
                    badges(*[(s, "") for s in skills])
                    st.caption("These skills are matched against each posting. Matching uses words already in your résumé only.")
                else:
                    st.info("No tracked skills were found. You can still continue; matching will rely on your goals.")
            else:
                st.caption("Upload a résumé or use the sample to see the skills we can match on.")
        a, b = st.columns([1, 1])
        if a.button("← Back"):
            st.session_state.onboard_step = 0
            st.rerun()
        if b.button("Continue", type="primary", disabled=c.active_name not in c.personal, use_container_width=True):
            st.session_state.onboard_step = 2
            st.rerun()

    elif step == 2:
        st.title("Shape your recruiting week")
        st.caption("A few questions so your plan fits your goals and your time. You can change any answer later in Settings.")
        main, side = st.columns([2, 1], gap="large")
        with main:
            goals = goals_editor(c.goals, "onboard")
        with side:
            goals_summary(goals)
        a, b = st.columns([1, 1])
        if a.button("← Back"):
            st.session_state.onboard_step = 1
            st.rerun()
        if b.button("Build my plan", type="primary", use_container_width=True):
            profile["goals"] = goals
            save_profile(c.student, profile)
            st.session_state.onboard_step = 3
            st.rerun()

    else:
        goals = c.goals
        first = (profile.get("name") or c.student).split()[0]
        st.title(f"Your first week, {first}")
        st.caption("Built from your goals: " + (", ".join(goals["interests"]) or "all career areas") + ". About " + goals["hours"] + " hours in total.")
        roles = weekly_roles(c)
        top = roles[0][0]["title"] if roles else None
        people = [f'{p["name"]} ({p["company"]})' for p in suggested_people(c, goals["chats"])]
        a, b, d = st.columns(3)
        a.metric("Coffee chats", goals["chats"], border=True)
        b.metric("Roles to review", min(goals["roles"], len(c.ranked)), border=True)
        d.metric("Tailored résumés", 1, border=True)
        with st.container(border=True, key="card-plan"):
            st.subheader("This week's checklist")
            for task in weekly_plan(goals, top, people):
                st.markdown(f'<span class="task-day">{task["day"].upper()}</span> &nbsp; **{escape(task["title"])}**  \n'
                            f'<small>{escape(task["detail"])} · about {task["minutes"]} min</small>', unsafe_allow_html=True)
        st.caption("People are fictional alumni records. Roles are real public postings; confirm each one on the original posting.")
        a, b = st.columns([1, 1])
        if a.button("← Adjust my answers"):
            st.session_state.onboard_step = 2
            st.rerun()
        if b.button("Start my week", type="primary", use_container_width=True):
            profile["onboarded"] = True
            save_profile(c.student, profile)
            st.session_state.onboard_step = 0
            go("dashboard")
