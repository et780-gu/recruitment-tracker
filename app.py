import streamlit as st
from demo_data import JOBS as DEMO_JOBS, ALUMNI, STATUSES, SAMPLE_RESUME
from services.discovery import snapshot
from services.mba_search import eligibility, masters_eligibility, mba_evidence, summer_internship_evidence, relevant_listing, classify, explore, FAMILIES, FIELDS
from storage import applications, save_status
from services.web_discovery import inventory_candidates, canonical
from services.published_inventory import load as load_published, PATH as INVENTORY_PATH
from services.search_index import build_index, career_matches
from services.job_filters import UNKNOWN, deadline, geography, posting_details
from services.presentation import apply_style, hero, role_header
from services.employer_names import display_employer
from services.resume_match import compare_skills, extract_text, skills_in
from services.resume_polish import polish_resume
from hashlib import sha256
import logging
logger = logging.getLogger(__name__)

st.set_page_config(page_title="Internship Assistant", page_icon="🎓", layout="wide")
apply_style()


def navigate(page_name):
    st.session_state.current_page = page_name


with st.container(key="internship-navigation"):
    nav, persona = st.columns([4, 1], gap="medium")
    nav.markdown('<div class="brand">Internship <span>Assistant</span></div>', unsafe_allow_html=True)
    page = nav.radio("Navigate", ["Home", "Dashboard", "Discover", "Job details", "My applications", "My résumés", "Alumni"], horizontal=True, label_visibility="collapsed", key="current_page")
    student = persona.selectbox("Demo student", ["Demo student A", "Demo student B", "Demo student C"], key="demo_persona")
if page == "Home":
    with st.container(key="home-intro"):
        st.title("Browse MBA internships")
        st.write("Search Summer 2027 opportunities, compare requirements, and keep track of applications.")
        st.button("Browse internships", type="primary", on_click=navigate, args=("Discover",))
    search, tracker = st.columns(2)
    with search, st.container(border=True, key="home-search"):
        st.subheader("Search and compare postings")
        st.write("Filter by career area, location, experience, work authorization, or deadline. Check the original posting for any missing details.")
    with tracker, st.container(border=True, key="home-tracker"):
        st.subheader("Try the application tracker")
        st.write("Choose a fictional demo student to save roles and track application status. The alumni directory also uses fictional records.")
    st.stop()

mode = "Live employer feeds"

# Reuse the public index across reruns. File changes invalidate it immediately.
# Only immutable public data is shared; application records are read separately.
@st.cache_resource(ttl=300, max_entries=3, show_spinner=False)
def public_index(version):
    published, published_at = load_published()
    jobs, metadata = build_index(published)
    return published, published_at, jobs, metadata

@st.cache_resource(ttl=300, max_entries=8, show_spinner=False)
def indexed_career_matches(version, active_ids, interests, _jobs):
    return career_matches(_jobs, interests)

def inventory_version():
    try:
        stat = INVENTORY_PATH.stat()
        return (stat.st_mtime_ns, stat.st_size)
    except FileNotFoundError:
        return (0, 0)

version = inventory_version()
try:
    published, published_at, JOBS, metadata = public_index(version)
except Exception:
    logger.exception("Unable to load published inventory")
    published, published_at, JOBS, metadata = [], None, [], {}
mba_matches = len(JOBS)
st.session_state.setdefault("resumes", {})
personal = st.session_state.resumes.setdefault(student, {})
active_resumes = st.session_state.setdefault("active_resumes", {})
active_name = active_resumes.get(student)
# Index only this session’s active résumé. Public listing caches stay résumé-free.
active_skills = personal[active_name]["skills"] if active_name in personal else None
alumni_by_employer = {}
for person in ALUMNI:
    alumni_by_employer.setdefault(person["company"].casefold(), []).append(person)
saved = applications(student)

# Legacy inventory is only needed when rendering existing saved applications.
live_jobs = published
if saved and page in ("Dashboard", "My applications"):
    old_jobs, _ = snapshot()
    combined = {j["id"]: j for j in old_jobs + inventory_candidates()}
    for job in published:
        old = combined.get(job["id"])
        if not old or job.get("checked", "") >= old.get("checked", ""):
            combined[job["id"]] = job
    live_jobs = list(combined.values())

def listing_context(job):
    alumni = alumni_by_employer.get(display_employer(job).casefold(), ())
    evidence = compare_skills(active_skills, job["description"]) if active_skills is not None else None
    return alumni, evidence


def match_summary(evidence):
    if evidence is None:
        return
    posting, matched = evidence
    if posting:
        score = round(100 * len(matched) / len(posting))
        st.caption(f"Résumé match: {score}% · {len(matched)} of {len(posting)} tracked skills")
    else:
        st.caption("Résumé match unavailable · no tracked skills stated in the description.")


def detail(job, *, include_header=True, context=None):
    alumni, evidence = listing_context(job) if context is None else context
    entry = metadata[job["id"]]
    if include_header:
        role_header(job, entry["categories"])
        match_summary(evidence)
    if evidence is not None:
        posting, matched = evidence
        if posting:
            st.caption("Skills found in both: " + (", ".join(sorted(matched)) or "None"))
            st.caption("Other tracked skills in the posting: " + (", ".join(sorted(posting - matched)) or "None"))
    if alumni:
        st.markdown("**Fictional school alumni at this employer**")
        for index, person in enumerate(alumni):
            name_col, connect_col = st.columns([2, 1])
            name_col.text(person["name"])
            if connect_col.button("in · Connect", key=f"connect-{job['id']}-{index}", help="Simulated LinkedIn connection"):
                st.info("This is a fictional profile. No LinkedIn request was sent.")
    years, visas, minimum, due = entry["details"]
    a,b,c = st.columns(3)
    a.caption("MBA year")
    a.write(", ".join(sorted(years)))
    b.caption("Work authorization")
    b.write(", ".join(visas) or UNKNOWN)
    c.caption("Deadline")
    c.write(due.isoformat() if due else UNKNOWN)
    if st.checkbox("Show eligibility and requirements", key="evidence-" + job["id"]):
        st.write("**Required experience:** " + (f"{minimum}+ years" if minimum is not None else UNKNOWN))
        if mode == "Live employer feeds":
            proof = masters_eligibility(job) or {}
            st.caption("MBA eligibility: " + (mba_evidence(job) or UNKNOWN))
            if not mba_evidence(job) and proof:
                st.caption("Master’s eligibility evidence: " + proof["degree_evidence"])
            st.caption("Summer 2027 timing: " + (summer_internship_evidence(job) or UNKNOWN))
        if visas:
            st.write("**Work authorization evidence**")
            for evidence in dict.fromkeys(visas.values()):
                st.text(evidence)
    save_area = st
    if include_header:
        primary, save_area = st.columns(2)
        if job["url"]:
            primary.link_button("View original posting", job["url"], type="primary", use_container_width=True)
        else:
            primary.caption("Fictional posting — no application link.")
    if save_area.button(
        "Saved to applications" if job["id"] in saved else "Save role",
        key="save-" + job["id"],
        disabled=job["id"] in saved,
        use_container_width=True,
    ):
        save_status(student, job["id"], "Saved")
        st.rerun()

if page == "Dashboard":
    st.title("Overview")
    hero()
    roles, tracked, applied = st.columns(3)
    roles.metric("Listings and leads", len(JOBS), border=True)
    tracked.metric("Tracked roles", len(saved), border=True)
    applied.metric("Applied", sum(status == "Applied" for status in saved.values()), border=True)

    st.subheader("Find an internship")
    if mode == "Fictional demo":
        st.caption("You’re viewing fictional postings.")
    elif JOBS:
        web_leads = sum(bool(job.get("verification")) for job in JOBS)
        st.caption(f"{mba_matches} MBA internship listings and leads. Confirm application availability on the original posting.")
    else:
        st.caption("Open Discover to view the latest internship inventory.")
    st.button("Browse internships", type="primary", on_click=navigate, args=("Discover",))

    st.subheader("Your applications")
    if saved:
        for job in (job for job in DEMO_JOBS + live_jobs if job["id"] in saved):
            with st.container(border=True):
                role_header(job, ())
                st.caption(saved[job["id"]])
        st.button("Manage applications", on_click=navigate, args=("My applications",))
    else:
        st.caption("Save a role from Discover to start tracking it.")

elif page == "Discover":
    st.title("Discover internships")
    if mode == "Live employer feeds":
        st.caption("Summer 2027 MBA internships and leads from the scheduled inventory.")
        if published_at:
            st.caption("Jobs last updated: " + published_at[:10])
        else:
            st.warning("The scheduled inventory is not available yet.")
        if st.button("Refresh Jobs"):
            public_index.clear()
            indexed_career_matches.clear()
            st.rerun()
    else:
        st.caption("Fictional demo dataset")
    rail, feed = st.columns([1, 3.6], gap="medium")
    with rail:
        st.subheader("Filters")
        query = st.text_input("Search internships", placeholder="Search by role, company, location or skill…").lower().strip()
        search_mode = st.radio("Explore internships", ["All listings","My career interests","Explore career pivots"], horizontal=True)
        interest_col, field_col = st, st
        interests = interest_col.multiselect("Career interests (optional)", list(FAMILIES))
        if search_mode != "All listings" and not interests:
            st.info("Select one or more career interests. Until then, all roles are shown.")
        if search_mode == "Explore career pivots":
            st.caption("Rule-based skill overlap; not an AI-generated fit score or guarantee of qualification.")
        selected_fields = field_col.multiselect("Fields", list(FIELDS))
        with st.expander("Eligibility, location and deadlines"):
            first, second = st, st
            mba_year = first.selectbox("Year in MBA", ["Any", "First year", "Second year", UNKNOWN])
            visa = second.selectbox("Visa and work authorization", [
                "Any", "Sponsorship offered", "Sponsorship not offered",
                "Work authorization required", "CPT accepted", "OPT accepted", UNKNOWN,
            ])
            experience = first.selectbox("Minimum years of experience required", [
                "Any", "0 years", "1–2 years", "3–5 years", "6+ years", UNKNOWN,
            ])
            places = {job["id"]: metadata[job["id"]]["places"] for job in JOBS}
            country = second.selectbox("Country", ["Any"] + sorted({
                nation for locations in places.values() for nation, _ in locations
            }))
            city = first.selectbox("City", ["Any"] + sorted({
                city for locations in places.values() for nation, city in locations
                if country == "Any" or nation == country
            }), key=f"city_filter_{country}")
            deadline_filter = second.selectbox("Application deadline", ["Any", "Date stated", UNKNOWN, "Due by date"])
            due_by = st.date_input("Due on or before") if deadline_filter == "Due by date" else None

    selected_families = set().union(*(FIELDS[field] for field in selected_fields))
    details = {}
    results = []
    for job in JOBS:
        entry = metadata[job["id"]]
        categories = entry["categories"]
        if query not in entry["searchable"] or (selected_families and not selected_families.intersection(categories)):
            continue
        if not any(
            (country == "Any" or country == nation) and (city == "Any" or city == locality)
            for nation, locality in places[job["id"]]
        ):
            continue
        years, visas, minimum, due = entry["details"]
        experience_band = (
            UNKNOWN if minimum is None else "0 years" if minimum == 0 else
            "1–2 years" if minimum <= 2 else "3–5 years" if minimum <= 5 else "6+ years"
        )
        if mba_year != "Any" and mba_year not in years:
            continue
        if visa != "Any" and visa not in (visas or {UNKNOWN}):
            continue
        if experience != "Any" and experience != experience_band:
            continue
        if deadline_filter == "Date stated" and due is None:
            continue
        if deadline_filter == UNKNOWN and due is not None:
            continue
        if due_by and (due is None or due > due_by):
            continue
        details[job["id"]] = due
        results.append(job)
    matches = {}
    if interests and search_mode != "All listings":
        matches = indexed_career_matches(version, tuple(j["id"] for j in JOBS), tuple(sorted(interests)), JOBS)
        if search_mode == "My career interests":
            results = [j for j in results if matches[j["id"]][0]]
        elif search_mode == "Explore career pivots":
            results = [j for j in results if not matches[j["id"]][0] and matches[j["id"]][1]]
    results.sort(key=lambda j:(-len(matches.get(j["id"], ([], []))[1]) if search_mode == "Explore career pivots" else 0,details[j["id"]] is None, details[j["id"]],j["title"].lower()))
    with feed:
        st.subheader(f"{len(results)} matching listings and leads")
        if active_skills is not None:
            st.caption(f"Matching against {active_name}. Percentages show skill overlap with the posting.")
        if not results:
            st.info("No matching listings or screened leads. Try a different filter or refresh the search.")
        signature = (query, search_mode, tuple(interests), tuple(selected_fields), mba_year, visa, experience, country, city, deadline_filter, due_by)
        if st.session_state.get("discover_filter_signature") != signature:
            st.session_state.discover_filter_signature = signature
            st.session_state.visible_roles = 8
        shown = st.session_state.visible_roles
        def load_more():
            st.session_state.visible_roles += 6

        for start in range(0, min(shown, len(results)), 2):
            row = st.columns(2, gap="medium")
            for column, job in zip(row, results[start:min(start + 2, shown)]):
                with column, st.container(border=True, key="listing-" + job["id"]):
                    role_header(job, metadata[job["id"]]["categories"])
                    context = listing_context(job)
                    alumni, evidence = context
                    match_summary(evidence)
                    if alumni:
                        label = "1 school alum works here" if len(alumni) == 1 else f"{len(alumni)} school alumni work here"
                        st.caption(label + " · fictional demo")
                    if job["url"]:
                        st.link_button("View original posting", job["url"])
                    with st.expander("Role details"):
                        if search_mode == "Explore career pivots" and interests:
                            st.caption("Transferable skill overlap: " + ", ".join(matches[job["id"]][1]))
                        detail(job, include_header=False, context=context)
        if len(results) > shown:
            st.button("Load more", on_click=load_more, use_container_width=True)
        elif results:
            st.caption(f"End of list · {len(results)} listings")
elif page == "Job details":
    st.title("Job details")
    if not JOBS:
        st.info("Refresh Jobs on Discover first.")
        st.stop()
    job_id = st.selectbox("Select posting", [j["id"] for j in JOBS], format_func=lambda x: next(j["title"] for j in JOBS if j["id"]==x))
    detail(next(j for j in JOBS if j["id"]==job_id))
elif page == "My applications":
    st.title("My applications")
    if not saved:
        st.info("Save a role from Discover to get started.")
    for job in DEMO_JOBS + live_jobs:
        if job["id"] in saved:
            with st.container(border=True):
                role_header(job, ())
                due = deadline(job)
                st.caption(display_employer(job) + " | Deadline: " + (due.isoformat() if due else UNKNOWN))
                if job.get("active") is False:
                    st.caption("No longer published in last successful feed.")
                status=st.selectbox("Status",STATUSES,index=STATUSES.index(saved[job["id"]]),key=student+"-"+job["id"])
                if status!=saved[job["id"]]:
                    save_status(student,job["id"],status)
                    st.rerun()
    st.caption("Scheduled reminders are not connected.")
elif page == "My résumés":
    st.title("My résumés")
    st.caption("Upload a fictional résumé (PDF, DOCX, or TXT, up to 2 MB), or use the sample. Files stay in this app session and are never sent to an AI provider.")
    st.caption("Discover measures how many tracked skills in the job description also appear in your selected résumé. The score is for the demo.")
    uploads = st.file_uploader("Upload sample résumés", type=["pdf", "docx", "txt"],
                               accept_multiple_files=True, key="uploads-" + student)
    if st.button("Add selected files", disabled=not uploads):
        for upload in uploads:
            data = upload.getvalue()
            try:
                resume_text = extract_text(upload.name, data)
            except ValueError as error:
                st.warning(f"{upload.name}: {error}")
                continue
            except Exception:
                st.warning(f"{upload.name}: Could not read this file. Try a text-based PDF, DOCX, or TXT.")
                continue
            personal[upload.name] = {"data": data, "skills": skills_in(resume_text)}
            active_resumes.setdefault(student, upload.name)
    if st.button("Use sample résumé"):
        sample = "Fictional MBA sample.txt"
        personal[sample] = {"data": SAMPLE_RESUME.encode("utf-8"), "skills": skills_in(SAMPLE_RESUME)}
        active_resumes[student] = sample
        st.session_state.pop("match-resume-" + student, None)
    if personal:
        names = list(personal)
        selected_name = active_resumes.get(student)
        selected = st.selectbox("Résumé used for matching", names,
                                index=names.index(selected_name) if selected_name in personal else 0,
                                key="match-resume-" + student)
        active_resumes[student] = selected
        for name, record in list(personal.items()):
            name_col, download_col, remove_col = st.columns([3, 1, 1])
            name_col.text(name)
            download_col.download_button("Download", record["data"], file_name=name, key="download-" + name)
            if remove_col.button("Remove", key="remove-" + name):
                del personal[name]
                st.session_state.pop("resume-polish-result", None)
                if selected == name:
                    active_resumes.pop(student, None)
                st.rerun()
        st.button("See internship matches", type="primary", on_click=navigate, args=("Discover",))
    with st.container(border=True):
        st.subheader("Polish for a job")
        st.caption("Choose a résumé and posting. Review the suggested edits before using the plain-text draft.")
        documents = {("saved", name): (name, record["data"]) for name, record in personal.items()}
        documents.update({("upload", i): (upload.name, upload.getvalue()) for i, upload in enumerate(uploads or [])})
        postings = {job["id"]: job for job in JOBS if job.get("description", "").strip()}
        postings.update({
            job["id"]: job for job in DEMO_JOBS + live_jobs
            if job["id"] in saved and job.get("description", "").strip()
        })
        document_col, job_col = st.columns(2)
        document = document_col.selectbox(
            "Résumé to polish", list(documents), index=len(personal) if uploads else (0 if documents else None),
            format_func=lambda key: documents[key][0] + (" · upload" if key[0] == "upload" else ""),
            placeholder="Upload or select a résumé", key="polish-document-" + student,
        )
        job_id = job_col.selectbox(
            "Target job", sorted(postings, key=lambda key: (key not in saved, postings[key]["title"].casefold())),
            index=None, placeholder="Choose a posting",
            format_func=lambda key: f"{postings[key]['title']} · {display_employer(postings[key])}"
            + (" · saved" if key in saved else ""),
            key="polish-job-" + student,
        )
        target = postings.get(job_id)
        result_key = "resume-polish-result"
        inputs = None
        if document in documents and target:
            filename, data = documents[document]
            description = target["description"]
            inputs = (student, filename, sha256(data).digest(), job_id, sha256(description.encode()).digest())
            with st.expander("Target job description"):
                st.text(description)
        if st.button("Polish résumé", type="primary", disabled=inputs is None):
            st.session_state.pop(result_key, None)
            try:
                source_text = extract_text(filename, data)
            except ValueError as error:
                st.warning(str(error))
            except Exception:
                st.warning("Could not read this file. Try a text-based PDF, DOCX, or TXT.")
            else:
                st.session_state[result_key] = (inputs, *polish_resume(source_text, description))
        result = st.session_state.get(result_key)
        if result and result[0] == inputs:
            _, polished, edits = result
            if edits:
                st.subheader("What changed")
                for number, edit in enumerate(edits, start=1):
                    with st.expander(f"Edit {number}: {edit.reason}"):
                        before, after = st.columns(2)
                        before.markdown("**Before**")
                        before.text(edit.before)
                        after.markdown("**After**")
                        after.text(edit.after)
            else:
                st.info("No evidence-backed wording or ordering changes were found for this posting.")
            with st.expander("Preview polished résumé", expanded=True):
                st.text(polished)
            st.download_button("Download polished résumé (.txt)", polished, "polished-resume.txt", mime="text/plain")
else:
    st.title("Alumni directory")
    st.caption("All names and employer associations in this directory are fictional.")
    company = st.selectbox("Company", ["All"] + sorted({person["company"] for person in ALUMNI}))
    query = st.text_input("Search by name").strip().casefold()
    st.dataframe(
        [person for person in ALUMNI if (company == "All" or person["company"] == company)
         and query in person["name"].casefold()],
        use_container_width=True, hide_index=True,
    )
