"""Tracker: every saved role with its status, deadline and posting (from the original My applications page)."""
import streamlit as st

from demo_data import STATUSES
from services.employer_names import display_employer
from services.job_filters import UNKNOWN, deadline
from services.presentation import badges, kicker, role_header
from storage import remove_application, save_status
from views.context import ctx, go, legacy_jobs


def render():
    c = ctx()
    kicker("Full-time roles" if (c.profile or {}).get("goal") == "fulltime" else "Summer 2027 internships")
    head, add = st.columns([4, 1], vertical_alignment="bottom")
    head.title("Application tracker")
    if add.button("Add a role", type="primary", use_container_width=True):
        go("jobs")

    rows = [job for job in legacy_jobs(c) if job["id"] in c.saved]
    counts = {s: sum(c.saved[j["id"]] == s for j in rows) for s in STATUSES}
    options = ["All"] + STATUSES
    status_filter = st.segmented_control("Status", options, default="All", key="tracker-filter",
                                         format_func=lambda s: f"{s} · {len(rows) if s == 'All' else counts[s]}", label_visibility="collapsed") or "All"
    shown = [j for j in rows if status_filter == "All" or c.saved[j["id"]] == status_filter]

    main, side = st.columns([3, 1.1], gap="large")
    with main:
        if not rows:
            st.info("No roles tracked yet. Save roles from Jobs and they appear here.")
        elif not shown:
            st.info("Nothing at this stage yet.")
        for job in shown:
            with st.container(border=True, key="card-app-" + job["id"]):
                info, status_col, actions = st.columns([3, 1.3, 1.2], vertical_alignment="center")
                with info:
                    role_header(job, ())
                    due = deadline(job)
                    items = [("Deadline: " + (due.isoformat() if due else UNKNOWN), "")]
                    if job.get("active") is False:
                        items.append(("No longer in the latest feed", "amber"))
                    badges(*items)
                current = c.saved[job["id"]]
                status = status_col.selectbox("Status", STATUSES, index=STATUSES.index(current), key=f"{c.student}-{job['id']}")
                if status != current:
                    save_status(c.student, job["id"], status)
                    st.toast(f"Status updated to {status}")
                    st.rerun()
                if job.get("url"):
                    actions.link_button("Posting ↗", job["url"], use_container_width=True)
                if actions.button("Remove", key="remove-" + job["id"], use_container_width=True):
                    remove_application(c.student, job["id"])
                    st.toast("Removed from your tracker")
                    st.rerun()
    with side:
        with st.container(border=True, key="card-reminders"):
            st.subheader("Reminders")
            stated = sum(deadline(j) is not None for j in rows)
            st.caption(f"{stated} of your roles {'has' if stated == 1 else 'have'} a stated deadline. "
                       "Scheduled reminders are not connected yet, so check each posting directly.")
        with st.container(key="dark-plan"):
            st.subheader("This week's plan")
            st.caption("Apply to your top 2 saved roles by Friday, with a tailored résumé for each.")
            if st.button("Tailor a résumé", type="primary", use_container_width=True):
                go("resume")
