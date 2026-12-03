import streamlit as st
from demo_data import JOBS as DEMO_JOBS, ALUMNI, STATUSES
from services.discovery import snapshot
from services.mba_search import eligibility, masters_eligibility, mba_evidence, summer_internship_evidence, relevant_listing, classify, explore, FAMILIES, FIELDS
from storage import applications, save_status
from services.web_discovery import inventory_candidates, canonical
from services.published_inventory import load as load_published
from services.job_filters import UNKNOWN, deadline, geography, posting_details
from services.presentation import apply_style, hero, role_header
import logging
logger = logging.getLogger(__name__)

st.set_page_config(page_title="Internship Assistant", page_icon="🎓", layout="wide")
apply_style()
with st.sidebar:
    st.markdown('<div class="brand">Internship<span> Assistant</span></div>', unsafe_allow_html=True)
    st.caption("Georgetown MBA · Applied AI Lab")
    st.divider()
page = st.sidebar.radio(
    "Navigate",
    ["Dashboard", "Discover", "Job details", "My applications", "My résumés", "Alumni"],
    horizontal=False,
    label_visibility="collapsed",
    key="current_page",
)
st.sidebar.divider()
student = st.sidebar.selectbox("Fictional student", ["Demo student A", "Demo student B", "Demo student C"])
mode = st.sidebar.selectbox("Inventory", ["Live employer feeds", "Fictional demo"])
st.sidebar.caption("Course prototype · Fictional student profiles")
live_jobs, sources = snapshot()
web_jobs = inventory_candidates()
try:
    published, published_at = load_published()
except Exception:
    logger.exception("Unable to load published inventory")
    published, published_at = [], None
# Prefer newer scheduled records for the same stable job ID; retain local history.
combined = {j["id"]:j for j in live_jobs + web_jobs}
for j in published:
    old = combined.get(j["id"])
    if not old or j.get("checked","") >= old.get("checked",""):
        combined[j["id"]] = j
live_jobs = list(combined.values())
# Discover uses the scheduled, durable inventory only. Local records remain
# available for application history, but cannot crowd out published MBA roles.
unique = {}
for job in published:
    if job["active"] and eligibility(job):
        url = canonical(job["url"])
        if url not in unique or (unique[url].get("verification") and not job.get("verification")):
            unique[url] = job
mba_matches = len(unique)
JOBS = list(unique.values()) if mode == "Live employer feeds" else DEMO_JOBS
st.session_state.setdefault("resumes", {})

saved = applications(student)

def navigate(page_name):
    st.session_state.current_page = page_name

def detail(job):
    role_header(job, classify(job))
    years, visas, minimum, due = posting_details(job)
    a,b,c = st.columns(3)
    a.caption("MBA year")
    a.write(", ".join(sorted(years)))
    b.caption("Work authorization")
    b.write(", ".join(visas) or UNKNOWN)
    c.caption("Deadline")
    c.write(due.isoformat() if due else UNKNOWN)
    with st.expander("Qualifications and job description"):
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
        st.text(job["description"])
        st.caption("AI résumé matching and polishing are not connected yet.")
    primary, secondary, _ = st.columns([1.3,1.3,2])
    if job["url"]:
        primary.link_button("View original posting", job["url"], type="primary", use_container_width=True)
    else:
        primary.caption("Fictional posting — no application link.")
    if secondary.button(
        "Saved to applications" if job["id"] in saved else "Save role",
        key="save-" + job["id"],
        disabled=job["id"] in saved,
        use_container_width=True,
    ):
        save_status(student, job["id"], "Saved")
        st.rerun()

if page == "Dashboard":
    st.markdown('<div class="eyebrow">YOUR WORKSPACE</div>', unsafe_allow_html=True)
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
        st.caption(f"{mba_matches} listings have explicit MBA evidence. {web_leads} are web leads whose opening status is unconfirmed.")
    else:
        st.caption("Open Discover to view the latest internship inventory.")
    st.button("Browse internships", type="primary", on_click=navigate, args=("Discover",))

    st.subheader("Your applications")
    if saved:
        for job in (job for job in DEMO_JOBS + live_jobs if job["id"] in saved):
            with st.container(border=True):
                st.text(job["title"])
                st.caption(f"{job['company']} · {saved[job['id']]}")
        st.button("Manage applications", on_click=navigate, args=("My applications",))
    else:
        st.caption("Save a role from Discover to start tracking it.")

elif page == "Discover":
    st.markdown('<div class="eyebrow">OPPORTUNITIES</div>', unsafe_allow_html=True)
    st.title("Discover internships")
    if mode == "Live employer feeds":
        st.caption("Summer 2027 MBA internships and leads from the scheduled inventory.")
        if published_at:
            st.caption("Inventory last updated: " + published_at[:10])
        else:
            st.warning("The scheduled inventory is not available yet.")
        if st.button("Refresh live inventory"):
            # Reload the latest published inventory; network discovery is scheduled separately.
            st.rerun()
    else:
        st.caption("Fictional demo dataset")
    query = st.text_input("Search internships", placeholder="Search by role, company, location or skill…").lower().strip()
    search_mode = st.radio("Explore internships", ["All listings","My career interests","Explore career pivots"], horizontal=True)
    interest_col, field_col = st.columns(2)
    interests = interest_col.multiselect("Career interests (optional)", list(FAMILIES))
    if search_mode != "All listings" and not interests:
        st.info("Select one or more career interests. Until then, all roles are shown.")
    if search_mode == "Explore career pivots":
        st.caption("Rule-based skill overlap; not an AI-generated fit score or guarantee of qualification.")
    selected_fields = field_col.multiselect("Fields", list(FIELDS))
    with st.expander("Eligibility, location and deadline filters"):
        first, second = st.columns(2)
        mba_year = first.selectbox("Year in MBA", ["Any", "First year", "Second year", UNKNOWN])
        visa = second.selectbox("Visa and work authorization", [
            "Any", "Sponsorship offered", "Sponsorship not offered",
            "Work authorization required", "CPT accepted", "OPT accepted", UNKNOWN,
        ])
        experience = first.selectbox("Minimum years of experience required", [
            "Any", "0 years", "1–2 years", "3–5 years", "6+ years", UNKNOWN,
        ])
        places = {job["id"]: geography(job) for job in JOBS}
        country = second.selectbox("Country", ["Any"] + sorted({
            nation for locations in places.values() for nation, _ in locations
        }))
        city = first.selectbox("City", ["Any"] + sorted({
            city for locations in places.values() for nation, city in locations
            if country == "Any" or nation == country
        }), key=f"city_filter_{country}")
        deadline_filter = second.selectbox("Application deadline", ["Any", "Date stated", UNKNOWN, "Due by date"])
        due_by = st.date_input("Due on or before") if deadline_filter == "Due by date" else None
        mba_only = mode == "Live employer feeds"

    selected_families = set().union(*(FIELDS[field] for field in selected_fields))
    details = {}
    results = []
    for job in JOBS:
        categories = classify(job)
        searchable = " ".join([job["title"], job["company"], job["location"], job["description"], *categories])
        if query not in searchable.lower() or (selected_families and not selected_families.intersection(categories)):
            continue
        if mba_only and not eligibility(job):
            continue
        if not any(
            (country == "Any" or country == nation) and (city == "Any" or city == locality)
            for nation, locality in places[job["id"]]
        ):
            continue
        years, visas, minimum, due = posting_details(job)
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
    if interests and search_mode == "My career interests":
        results = [j for j in results if explore(j, interests)[0]]
    elif interests and search_mode == "Explore career pivots":
        results = [j for j in results if not explore(j, interests)[0] and explore(j, interests)[1]]
    results.sort(key=lambda j:(-len(explore(j, interests)[1]) if search_mode == "Explore career pivots" else 0,details[j["id"]] is None, details[j["id"]],j["title"].lower()))
    if mode == "Live employer feeds":
        st.caption(f"{mba_matches} listings and leads have explicit MBA evidence before filters.")
    if not results:
        st.info("No matching listings or screened leads. Try a different filter or refresh the search.")
    st.subheader(f"{len(results)} matching listings and leads")
    page_size=12
    page_number=st.selectbox("Results page",list(range(1,max(1,(len(results)+page_size-1)//page_size)+1)))
    for job in results[(page_number-1)*page_size:page_number*page_size]:
        with st.container(border=True):
            if search_mode == "Explore career pivots" and interests:
                st.caption("Transferable skill overlap: " + ", ".join(explore(job, interests)[1]))
            detail(job)
elif page == "Job details":
    st.title("Job details")
    if not JOBS:
        st.info("Refresh inventory on Discover first.")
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
                st.subheader(job["title"])
                due = deadline(job)
                st.caption(job["company"] + " | Deadline: " + (due.isoformat() if due else UNKNOWN))
                if job.get("active") is False:
                    st.caption("No longer published in last successful feed.")
                status=st.selectbox("Status",STATUSES,index=STATUSES.index(saved[job["id"]]),key=student+"-"+job["id"])
                if status!=saved[job["id"]]:
                    save_status(student,job["id"],status)
                    st.rerun()
    st.caption("Scheduled reminders are not connected.")
elif page == "My résumés":
    st.title("My résumés")
    st.warning("Use fictional résumés only. Files stay in this browser session and are not sent to an AI provider.")
    uploads=st.file_uploader("Upload fictional résumé versions",type=["pdf","docx","txt"],accept_multiple_files=True,key="uploads-"+student)
    personal=st.session_state.resumes.setdefault(student,{})
    if st.button("Add selected files"):
        for f in uploads:
            personal[f.name]=f.getvalue()
    for name,data in list(personal.items()):
        a,b,c=st.columns([3,1,1])
        a.write(name)
        b.download_button("Download",data,file_name=name,key="download-"+name)
        if c.button("Remove",key="remove-"+name):
            del personal[name]
            st.rerun()
    st.info("Résumé matching and tailoring will be implemented in the AI workstream.")
else:
    st.title("Alumni directory")
    st.caption("150 entirely fictional records. Email addresses are non-deliverable.")
    company=st.selectbox("Company",["All"]+sorted({a["company"] for a in ALUMNI}))
    query=st.text_input("Name or role").lower()
    st.dataframe([a for a in ALUMNI if (company=="All" or a["company"]==company) and query in (a["name"]+" "+a["role"]).lower()],use_container_width=True,hide_index=True)
