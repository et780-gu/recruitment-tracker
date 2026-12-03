from datetime import date

import streamlit as st
from demo_data import JOBS as DEMO_JOBS, ALUMNI, STATUSES, DEMO_RESUMES, DEMO_ROLE_REQUIREMENTS
from services.discovery import snapshot, refresh_jobs
from services.mba_search import eligibility, classify, explore, FAMILIES
from storage import applications, save_status
from services.web_discovery import configured, discover, candidates, diagnostics, inventory_candidates, canonical

st.set_page_config(page_title="Internship Assistant", page_icon="🎓", layout="wide")
st.sidebar.title("Internship Assistant")
page = st.sidebar.radio("Navigate", ["Discover","Job details","My applications","My résumés","Alumni"])
student = st.sidebar.selectbox("Fictional student", ["Demo student A","Demo student B","Demo student C"])
st.sidebar.caption("Course prototype • fictional students and alumni")
mode = st.sidebar.radio("Inventory", ["Live employer feeds","Fictional demo"])
live_jobs, sources = snapshot()
web_jobs = inventory_candidates()
live_jobs = live_jobs + web_jobs
unique = {}
for j in live_jobs:
    if j["active"] and eligibility(j):
        unique.setdefault(canonical(j["url"]),j)
JOBS = list(unique.values()) if mode == "Live employer feeds" else DEMO_JOBS
st.session_state.setdefault("resumes", {})

saved = applications(student)

def detail(job):
    st.subheader(job["title"])
    st.caption(job["company"] + " | " + job["location"])
    if job.get("verification"):
        st.warning(job["verification"])
        st.caption("Search checked: " + job["checked"])
    with st.expander("Job description"):
        st.text(job["description"])
    if mode == "Live employer feeds" and eligibility(job):
        proof = eligibility(job)
        st.caption("MBA eligibility: " + proof["mba_evidence"])
        st.caption("Summer term evidence: " + proof["term_evidence"])
    st.caption("Career areas: " + ", ".join(classify(job)))
    st.write("**Sponsorship:** " + job["sponsorship"])
    st.caption(job["evidence"])
    st.write("**Experience:** " + job["experience"])
    st.write("**Deadline:** " + job["deadline"])
    if mode == "Fictional demo":
        requirements = DEMO_ROLE_REQUIREMENTS.get(job["id"], ())
        matches = {
            name: [phrase for phrase in requirements if phrase in resume.lower()]
            for name, resume in DEMO_RESUMES.items()
        }
        best_name = max(matches, key=lambda name: len(matches[name]))
        best = matches[best_name]
        if best and sum(len(phrases) == len(best) for phrases in matches.values()) == 1:
            st.write(f"**Suggested fictional résumé:** {best_name}")
            st.caption(f"Matching phrases in the sample résumé: {', '.join(best)}.")
        else:
            st.caption("No clear match across the sample résumés.")
    else:
        st.info("Résumé matching for live postings is not connected yet.")
    alumni = [record for record in ALUMNI if record["company"].strip().casefold() == job["company"].strip().casefold()]
    with st.expander("Alumni at this employer (fictional directory)"):
        if alumni:
            st.dataframe([{field: record[field] for field in ("name", "role")} for record in alumni], hide_index=True)
        else:
            st.caption("No matching records in the fictional directory.")
    if job["url"]:
        st.link_button("Check posting" if job.get("verification") else "Original posting", job["url"])
    else:
        st.caption("Fictional posting — no application link.")
    if st.button("Save role", key="save-" + job["id"]):
        if job["id"] not in saved:
            save_status(student, job["id"], "Saved")
        st.success("Role saved.")

if page == "Discover":
    st.title("Find your next internship")
    if mode == "Live employer feeds":
        st.caption("Summer 2027 MBA internships • explicit posting evidence required")
        if st.button("Refresh live inventory"):
            with st.spinner("Searching Greenhouse, Lever and Workday employer sites..."):
                refresh_jobs()
            st.rerun()
        if not sources:
            st.info("Click Refresh live inventory to fetch actual postings.")
        if sources:
            st.caption(f"{len(sources)} historical sources; {sum(not x['error'] for x in sources)} last attempt successful; {sum(bool(x['error']) for x in sources)} last attempt failed (failed-only sources paused).")
        with st.expander("Source status and last successful refresh", expanded=not bool(JOBS)):
            for source in sources:
                st.write(source["board"] + " | " + (source["success"] or "No successful refresh"))
                if source["error"]:
                    st.warning(source["error"] + " — previous inventory retained if available.")
    else:
        st.caption("Fictional demo dataset")
    if mode == "Live employer feeds":
        with st.expander("Discover more internships across the web", expanded=True):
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
    a,b,c,d = st.columns(4)
    a.metric("Listings & leads", len(JOBS))
    b.metric("Web leads", sum(bool(j.get("verification")) for j in JOBS))
    c.metric("Tracked roles", len(saved))
    d.metric("Applied", sum(v=="Applied" for v in saved.values()))
    search_mode = st.radio("Explore internships", ["All MBA internships","My career interests","Explore career pivots"], horizontal=True)
    interests = st.multiselect("Career interests (optional)", list(FAMILIES))
    if search_mode != "All MBA internships" and not interests:
        st.info("Select one or more career interests. Until then, all roles are shown.")
    if search_mode == "Explore career pivots":
        st.caption("Rule-based skill overlap; not an AI-generated fit score or guarantee of qualification.")
    query = st.text_input("Search roles, companies, locations or skills").lower().strip()
    a,b,c = st.columns(3)
    sponsorship = a.selectbox("Sponsorship", ["All","Offered","Not offered","Not stated"])
    experience = b.selectbox("Experience", ["All","0–2 years","Not stated"])
    location = c.selectbox("Location", ["All"]+sorted({j["location"] for j in JOBS}))
    confirmed = st.checkbox("Confirmed deadlines only")
    results = [j for j in JOBS if query in (j["title"]+" "+j["company"]+" "+j["location"]+" "+j["description"]+" "+" ".join(classify(j))).lower()
               and (sponsorship=="All" or j["sponsorship"]==sponsorship)
               and (experience=="All" or j["experience"]==experience)
               and (location=="All" or j["location"]==location)
               and (not confirmed or j["deadline"]!="Not stated")]
    if interests and search_mode == "My career interests":
        results = [j for j in results if explore(j, interests)[0]]
    elif interests and search_mode == "Explore career pivots":
        results = [j for j in results if not explore(j, interests)[0] and explore(j, interests)[1]]
    results.sort(key=lambda j:(-len(explore(j, interests)[1]) if search_mode == "Explore career pivots" else 0,j["deadline"]=="Not stated",j["deadline"]))
    if mode == "Live employer feeds":
        st.caption(f"{sum(j['active'] and not eligibility(j) for j in live_jobs)} candidate listings withheld because MBA or Summer 2027 evidence is missing or conflicting.")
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
                st.caption(job["company"]+" | Deadline: "+job["deadline"])
                if saved[job["id"]] == "Saved" and job.get("active") is not False:
                    try:
                        deadline = date.fromisoformat(job["deadline"])
                    except ValueError:
                        deadline = None
                    if deadline is not None:
                        days_left = (deadline - date.today()).days
                        if days_left == 0:
                            st.warning("Application due today.")
                        elif days_left > 0:
                            st.info(f"Saved role deadline: {deadline.isoformat()} ({days_left} days left).")
                if job.get("active") is False:
                    st.caption("No longer published in last successful feed.")
                status=st.selectbox("Status",STATUSES,index=STATUSES.index(saved[job["id"]]),key=student+"-"+job["id"])
                if status!=saved[job["id"]]:
                    save_status(student,job["id"],status)
                    st.rerun()
    st.caption("Deadline reminders appear here for saved roles with confirmed upcoming dates.")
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
