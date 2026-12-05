"""Jobs: this week's ranked roles, saved roles and the full inventory, with every Discover filter."""
import streamlit as st

from services.employer_names import display_employer
from services.job_filters import UNKNOWN
from services.mba_search import FAMILIES, FIELDS, masters_eligibility, mba_evidence, summer_internship_evidence
from services.presentation import FIT_CLASS, badges, kicker, reasons, role_header
from services.resume_match import compare_skills
from storage import save_status
from views.context import ctx, indexed_career_matches, public_index, weekly_roles


def listing_context(c, job):
    alumni = c.alumni_by_employer.get(display_employer(job).casefold(), ())
    evidence = compare_skills(c.active_skills, job["description"]) if c.active_skills is not None else None
    return alumni, evidence


def detail(c, job, context):
    """Role details: skills, alumni, eligibility evidence and the save action (from the original Discover page)."""
    alumni, evidence = context
    entry = c.metadata[job["id"]]
    if evidence is not None:
        posting, matched = evidence
        if posting:
            st.caption("Skills found in both: " + (", ".join(sorted(matched)) or "None"))
            st.caption("Other tracked skills in the posting: " + (", ".join(sorted(posting - matched)) or "None"))
        else:
            st.caption("Résumé match unavailable · no tracked skills stated in the description.")
    years, visas, minimum, due = entry["details"]
    a, b, d = st.columns(3)
    a.caption("MBA year")
    a.write(", ".join(sorted(years)))
    b.caption("Work authorization")
    b.write(", ".join(visas) or UNKNOWN)
    d.caption("Deadline")
    d.write(due.isoformat() if due else UNKNOWN)
    st.write("**Required experience:** " + (f"{minimum}+ years" if minimum is not None else UNKNOWN))
    proof = masters_eligibility(job) or {}
    st.caption("MBA eligibility: " + (mba_evidence(job) or UNKNOWN))
    if not mba_evidence(job) and proof:
        st.caption("Master’s eligibility evidence: " + proof["degree_evidence"])
    st.caption("Summer 2027 timing: " + (summer_internship_evidence(job) or UNKNOWN))
    if visas:
        st.write("**Work authorization evidence**")
        for text in dict.fromkeys(visas.values()):
            st.text(text)
    if alumni:
        st.markdown("**Fictional school alumni at this employer**")
        for person in alumni:
            st.caption(person["name"] + " · open People to plan outreach")


def render():
    c = ctx()
    kicker("Summer 2027 · inventory updated " + (c.published_at[:10] if c.published_at else "not available"))
    st.title("Roles for you")

    tab = st.segmented_control("List", ["This week", "Saved", "All roles"], default="This week", key="jobs-tab", label_visibility="collapsed")
    tab = tab or "This week"
    rail, feed = st.columns([1, 3.2], gap="large")

    with rail:
        st.subheader("Filters")
        query = st.text_input("Search", placeholder="Role, company, location or skill").lower().strip()
        g = c.goals
        if g["interests"] or g["locations"]:
            st.caption("From your goals: " + ", ".join(g["interests"] + g["locations"]) + ". Edit them in Settings.")
        search_mode = st.radio("Explore", ["All listings", "My career interests", "Explore career pivots"])
        interests = st.multiselect("Career interests", list(FAMILIES), default=[i for i in g["interests"] if i in FAMILIES])
        if search_mode == "Explore career pivots":
            st.caption("Rule-based skill overlap; not an AI-generated fit score or guarantee of qualification.")
        selected_fields = st.multiselect("Fields", list(FIELDS))
        with st.expander("Eligibility, location and deadlines"):
            mba_year = st.selectbox("Year in MBA", ["Any", "First year", "Second year", UNKNOWN])
            visa = st.selectbox("Visa and work authorization", ["Any", "Sponsorship offered", "Sponsorship not offered",
                                                               "Work authorization required", "CPT accepted", "OPT accepted", UNKNOWN])
            experience = st.selectbox("Minimum years of experience required", ["Any", "0 years", "1–2 years", "3–5 years", "6+ years", UNKNOWN])
            places = {job["id"]: c.metadata[job["id"]]["places"] for job in c.jobs}
            country = st.selectbox("Country", ["Any"] + sorted({n for locs in places.values() for n, _ in locs}))
            city = st.selectbox("City", ["Any"] + sorted({town for locs in places.values() for n, town in locs if country == "Any" or n == country}), key=f"city_filter_{country}")
            deadline_filter = st.selectbox("Application deadline", ["Any", "Date stated", UNKNOWN, "Due by date"])
            due_by = st.date_input("Due on or before") if deadline_filter == "Due by date" else None
        if st.button("Refresh jobs", use_container_width=True):
            public_index.clear()
            indexed_career_matches.clear()
            st.session_state.pop("_ranked", None)
            st.rerun()

    fit = {job["id"]: (label, why) for job, label, why in c.ranked}
    if tab == "This week":
        pool = [job for job, _, _ in weekly_roles(c)]
    elif tab == "Saved":
        pool = [job for job, _, _ in c.ranked if job["id"] in c.saved]
    else:
        pool = [job for job, _, _ in c.ranked]

    selected_families = set().union(*(FIELDS[f] for f in selected_fields))
    results = []
    for job in pool:
        entry = c.metadata[job["id"]]
        if query not in entry["searchable"] or (selected_families and not selected_families.intersection(entry["categories"])):
            continue
        if not any((country == "Any" or country == n) and (city == "Any" or city == town) for n, town in entry["places"]):
            continue
        years, visas, minimum, due = entry["details"]
        band = UNKNOWN if minimum is None else "0 years" if minimum == 0 else "1–2 years" if minimum <= 2 else "3–5 years" if minimum <= 5 else "6+ years"
        if mba_year != "Any" and mba_year not in years:
            continue
        if visa != "Any" and visa not in (visas or {UNKNOWN}):
            continue
        if experience != "Any" and experience != band:
            continue
        if deadline_filter == "Date stated" and due is None:
            continue
        if deadline_filter == UNKNOWN and due is not None:
            continue
        if due_by and (due is None or due > due_by):
            continue
        results.append(job)

    matches = {}
    if interests and search_mode != "All listings":
        matches = indexed_career_matches(c.version, tuple(j["id"] for j in c.jobs), tuple(sorted(interests)), c.jobs)
        if search_mode == "My career interests":
            results = [j for j in results if matches[j["id"]][0]]
        else:
            results = [j for j in results if not matches[j["id"]][0] and matches[j["id"]][1]]
            results.sort(key=lambda j: -len(matches[j["id"]][1]))

    with feed:
        label = {"This week": f"{len(results)} of this week's {c.goals['roles']} roles", "Saved": f"{len(results)} saved roles", "All roles": f"{len(results)} roles"}[tab]
        st.subheader(label)
        if c.active_skills is not None:
            st.caption(f"Matching against {c.active_name}. Fit combines your goals, your résumé's skills and stated locations.")
        if not results:
            st.info("No saved roles yet. Save roles from This week or All roles." if tab == "Saved" else "No roles match these filters. Try a different filter or refresh the jobs.")
        signature = (tab, query, search_mode, tuple(interests), tuple(selected_fields), mba_year, visa, experience, country, city, deadline_filter, due_by)
        if st.session_state.get("jobs_signature") != signature:
            st.session_state.jobs_signature = signature
            st.session_state.visible_roles = 8
        shown = st.session_state.visible_roles

        for start in range(0, min(shown, len(results)), 2):
            for column, job in zip(st.columns(2, gap="medium"), results[start:min(start + 2, shown)]):
                with column, st.container(border=True, key="listing-" + job["id"]):
                    context = listing_context(c, job)
                    alumni, evidence = context
                    role_header(job, c.metadata[job["id"]]["categories"][:3])
                    label_text, why = fit.get(job["id"], ("Possible fit", []))
                    items = [(label_text, FIT_CLASS[label_text]), ("Sponsorship: " + job.get("sponsorship", "Not stated"), ""),
                             ("Deadline: " + job.get("deadline", "Not stated"), "")]
                    if job["id"] in c.saved:
                        items.append(("Saved · " + c.saved[job["id"]], "positive"))
                    if alumni:
                        items.append((f"{len(alumni)} alum{'ni' if len(alumni) > 1 else ''} · fictional", ""))
                    badges(*items)
                    if search_mode == "Explore career pivots" and interests and matches:
                        st.caption("Transferable skill overlap: " + ", ".join(matches[job["id"]][1]))
                    with st.expander("Why this fits and role details"):
                        reasons(why)
                        st.caption("Fit is an estimate from your goals, résumé skills and the posting text.")
                        detail(c, job, context)
                    a, b, d = st.columns(3)
                    if job["url"]:
                        a.link_button("Posting ↗", job["url"], use_container_width=True)
                    saved = job["id"] in c.saved
                    if b.button("Saved ✓" if saved else "Save", key="save-" + job["id"], disabled=saved, use_container_width=True):
                        save_status(c.student, job["id"], "Saved")
                        st.toast("Saved to your tracker")
                        st.rerun()
                    if d.button("Tailor", key="tailor-" + job["id"], use_container_width=True, disabled=not job.get("description", "").strip()):
                        st.session_state[f"polish-job-{c.student}"] = job["id"]
                        st.switch_page(st.session_state["pages"]["resume"])

        if len(results) > shown:
            st.button("Load more", on_click=lambda: st.session_state.update(visible_roles=st.session_state.visible_roles + 6), use_container_width=True)
        elif results:
            st.caption(f"End of list · {len(results)} roles")
