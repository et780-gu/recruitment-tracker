import streamlit as st
from demo_data import JOBS as DEMO_JOBS, ALUMNI, STATUSES
from services.discovery import snapshot, refresh_jobs
from services.mba_search import eligibility, summer_internship_evidence, classify, explore, FAMILIES
from storage import applications, save_status
from services.web_discovery import configured, discover, diagnostics, inventory_candidates, canonical

st.set_page_config(page_title="Internship Assistant", page_icon="🎓", layout="centered")
st.title("Internship Assistant")
page = st.radio(
    "Navigate",
    ["Dashboard", "Discover", "Job details", "My applications", "My résumés", "Alumni"],
    horizontal=True,
    label_visibility="collapsed",
    key="current_page",
)
profile, inventory = st.columns(2)
student = profile.selectbox("Fictional student", ["Demo student A", "Demo student B", "Demo student C"])
mode = inventory.selectbox("Inventory", ["Live employer feeds", "Fictional demo"])
st.divider()
live_jobs, sources = snapshot()
web_jobs = inventory_candidates()
live_jobs = live_jobs + web_jobs
unique = {}
for j in live_jobs:
    if j["active"] and eligibility(j):
        unique.setdefault(canonical(j["url"]),j)
mba_matches = len(unique)
for job in live_jobs:
    if job["active"] and not job.get("verification") and summer_internship_evidence(job):
        unique.setdefault(canonical(job["url"]), job)
JOBS = list(unique.values()) if mode == "Live employer feeds" else DEMO_JOBS
st.session_state.setdefault("resumes", {})

saved = applications(student)

def navigate(page_name):
    st.session_state.current_page = page_name

def detail(job):
    st.subheader(job["title"])
    st.caption(job["company"] + " | " + job["location"])
    if job.get("verification"):
        st.warning(job["verification"])
        st.caption("Search checked: " + job["checked"])
    with st.expander("Job description"):
        st.text(job["description"])
    if mode == "Live employer feeds":
        proof = eligibility(job)
        if proof:
            st.caption("MBA eligibility: " + proof["mba_evidence"])
            st.caption("Summer term evidence: " + proof["term_evidence"])
        else:
            st.caption("MBA eligibility: Not stated. Check the employer posting before applying.")
            st.caption("Summer term evidence: " + summer_internship_evidence(job))
    st.caption("Career areas: " + ", ".join(classify(job)))
    st.write("**Sponsorship:** " + job["sponsorship"])
    st.caption(job["evidence"])
    st.write("**Experience:** " + job["experience"])
    st.write("**Deadline:** " + job["deadline"])
    st.info("AI résumé matching and polishing are not connected yet.")
    if job["url"]:
        st.link_button("Check posting" if job.get("verification") else "Original posting", job["url"])
    else:
        st.caption("Fictional posting — no application link.")
    if st.button(
        "Saved to applications" if job["id"] in saved else "Save role",
        key="save-" + job["id"],
        disabled=job["id"] in saved,
    ):
        save_status(student, job["id"], "Saved")
        st.rerun()

if page == "Dashboard":
    st.header("Internship dashboard")
    st.caption("Summer 2027 MBA internships · Course prototype with fictional students and alumni")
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
        st.caption("Open Discover to refresh employer feeds or search for internships.")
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
    st.header("Find your next internship")
    if mode == "Live employer feeds":
        st.caption("Summer 2027 internships. Check each posting for MBA eligibility.")
        if st.button("Refresh live inventory"):
            with st.spinner("Searching Greenhouse, Lever and Workday employer sites..."):
                refresh_jobs()
            st.rerun()
        if not sources:
            st.info("Click Refresh live inventory to fetch actual postings.")
        if sources:
            st.caption(f"{len(sources)} historical sources; {sum(not x['error'] for x in sources)} last attempt successful; {sum(bool(x['error']) for x in sources)} last attempt failed (failed-only sources paused).")
        with st.expander("Employer feed status"):
            for source in sources:
                st.write(source["board"] + " | " + (source["success"] or "No successful refresh"))
                if source["error"]:
                    st.warning(source["error"] + " — previous inventory retained if available.")
    else:
        st.caption("Fictional demo dataset")
    if mode == "Live employer feeds":
        with st.expander("Search the web for more internships"):
            st.caption("Searches 20 MBA career families. Evidence-screened web leads appear in the main results, clearly marked as not independently confirmed open.")
            if not configured():
                st.warning("Web discovery is not configured. The app owner must add TAVILY_API_KEY to Streamlit secrets.")
            elif st.button("Search all MBA career families"):
                with st.spinner("Searching public career pages..."):
                    try:
                        discover()
                    except RuntimeError as exc:
                        st.warning(str(exc))
                    else:
                        st.rerun()
            logs = diagnostics()
            if logs:
                st.caption(f"{len(logs)} career searches recorded; {sum(x['returned'] for x in logs)} results; {sum(bool(x['error']) for x in logs)} errors.")
                st.dataframe(logs, hide_index=True)
            st.caption(f"{sum(j['active'] for j in web_jobs)} recent screened web leads in inventory before deduplication.")
    query = st.text_input("Search roles, companies, locations or skills").lower().strip()
    search_mode = st.radio("Explore internships", ["All MBA internships","My career interests","Explore career pivots"], horizontal=True)
    interests = st.multiselect("Career interests (optional)", list(FAMILIES))
    if search_mode != "All MBA internships" and not interests:
        st.info("Select one or more career interests. Until then, all roles are shown.")
    if search_mode == "Explore career pivots":
        st.caption("Rule-based skill overlap; not an AI-generated fit score or guarantee of qualification.")
    a,b,c = st.columns(3)
    sponsorship = a.selectbox("Sponsorship", ["All","Offered","Not offered","Not stated"])
    experience = b.selectbox("Experience", ["All","0–2 years","Not stated"])
    location = c.selectbox("Location", ["All"]+sorted({j["location"] for j in JOBS}))
    confirmed = st.checkbox("Confirmed deadlines only")
    mba_only = mode == "Live employer feeds" and st.checkbox("Require explicit MBA eligibility evidence")
    results = [j for j in JOBS if query in (j["title"]+" "+j["company"]+" "+j["location"]+" "+j["description"]+" "+" ".join(classify(j))).lower()
               and (sponsorship=="All" or j["sponsorship"]==sponsorship)
               and (experience=="All" or j["experience"]==experience)
               and (location=="All" or j["location"]==location)
               and (not confirmed or j["deadline"]!="Not stated")
               and (not mba_only or eligibility(j))]
    if interests and search_mode == "My career interests":
        results = [j for j in results if explore(j, interests)[0]]
    elif interests and search_mode == "Explore career pivots":
        results = [j for j in results if not explore(j, interests)[0] and explore(j, interests)[1]]
    results.sort(key=lambda j:(-len(explore(j, interests)[1]) if search_mode == "Explore career pivots" else 0,j["deadline"]=="Not stated",j["deadline"]))
    if mode == "Live employer feeds":
        st.caption(f"{mba_matches} listings and leads have explicit MBA evidence before filters.")
    if not results:
        st.info("No matching listings or screened leads. Try a different filter or refresh the search.")
    st.subheader(f"{len(results)} matching listings and leads")
    page_size=20
    page_number=st.selectbox("Results page",list(range(1,max(1,(len(results)+page_size-1)//page_size)+1)))
    for job in results[(page_number-1)*page_size:page_number*page_size]:
        with st.container(border=True):
            if search_mode == "Explore career pivots" and interests:
                st.caption("Transferable skill overlap: " + ", ".join(explore(job, interests)[1]))
            detail(job)
elif page == "Job details":
    st.header("Job details")
    if not JOBS:
        st.info("Refresh inventory on Discover first.")
        st.stop()
    job_id = st.selectbox("Select posting", [j["id"] for j in JOBS], format_func=lambda x: next(j["title"] for j in JOBS if j["id"]==x))
    detail(next(j for j in JOBS if j["id"]==job_id))
elif page == "My applications":
    st.header("My applications")
    if not saved:
        st.info("Save a role from Discover to get started.")
    for job in DEMO_JOBS + live_jobs:
        if job["id"] in saved:
            with st.container(border=True):
                st.subheader(job["title"])
                st.caption(job["company"]+" | Deadline: "+job["deadline"])
                if job.get("active") is False:
                    st.caption("No longer published in last successful feed.")
                status=st.selectbox("Status",STATUSES,index=STATUSES.index(saved[job["id"]]),key=student+"-"+job["id"])
                if status!=saved[job["id"]]:
                    save_status(student,job["id"],status)
                    st.rerun()
    st.caption("Scheduled reminders are not connected.")
elif page == "My résumés":
    st.header("My résumés")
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
    st.header("Alumni directory")
    st.caption("150 entirely fictional records. Email addresses are non-deliverable.")
    company=st.selectbox("Company",["All"]+sorted({a["company"] for a in ALUMNI}))
    query=st.text_input("Name or role").lower()
    st.dataframe([a for a in ALUMNI if (company=="All" or a["company"]==company) and query in (a["name"]+" "+a["role"]).lower()],use_container_width=True,hide_index=True)
