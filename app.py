import streamlit as st
from demo_data import JOBS, ALUMNI, STATUSES
from storage import applications, save_status

st.set_page_config(page_title="Internship Assistant", page_icon="🎓", layout="wide")
st.sidebar.title("Internship Assistant")
page = st.sidebar.radio("Navigate", ["Discover","Job details","My applications","My résumés","Alumni"])
student = st.sidebar.selectbox("Fictional student", ["Demo student A","Demo student B","Demo student C"])
st.sidebar.caption("Course prototype • fictional records only")
st.session_state.setdefault("resumes", {})
st.session_state.setdefault("selected_job", JOBS[0]["id"])
saved = applications(student)

def detail(job):
    st.subheader(job["title"])
    st.caption(job["company"] + " | " + job["location"])
    st.write(job["description"])
    st.write("**Sponsorship:** " + job["sponsorship"])
    st.caption(job["evidence"])
    st.write("**Experience:** " + job["experience"])
    st.write("**Deadline:** " + job["deadline"])
    st.info("AI résumé matching and polishing are not connected yet.")
    if job["url"]:
        st.link_button("Original posting", job["url"])
    else:
        st.caption("Fictional posting — no application link.")
    if st.button("Save role", key="save-" + job["id"]):
        if job["id"] not in saved:
            save_status(student, job["id"], "Saved")
        st.success("Role saved.")

if page == "Discover":
    st.title("Find your next internship")
    st.caption("Demo dataset • live discovery not connected")
    a,b,c = st.columns(3)
    a.metric("Demo openings", len(JOBS))
    b.metric("Tracked roles", len(saved))
    c.metric("Applied", sum(v=="Applied" for v in saved.values()))
    query = st.text_input("Search roles, companies or locations").lower().strip()
    a,b,c = st.columns(3)
    sponsorship = a.selectbox("Sponsorship", ["All","Offered","Not offered","Not stated"])
    experience = b.selectbox("Experience", ["All","0–2 years","Not stated"])
    location = c.selectbox("Location", ["All"]+sorted({j["location"] for j in JOBS}))
    confirmed = st.checkbox("Confirmed deadlines only")
    results = [j for j in JOBS if query in (j["title"]+" "+j["company"]+" "+j["location"]).lower()
               and (sponsorship=="All" or j["sponsorship"]==sponsorship)
               and (experience=="All" or j["experience"]==experience)
               and (location=="All" or j["location"]==location)
               and (not confirmed or j["deadline"]!="Not stated")]
    results.sort(key=lambda j:(j["deadline"]=="Not stated",j["deadline"]))
    st.subheader(f"{len(results)} matching internships")
    for job in results:
        with st.container(border=True):
            detail(job)
elif page == "Job details":
    st.title("Job details")
    job_id = st.selectbox("Select posting", [j["id"] for j in JOBS], format_func=lambda x: next(j["title"] for j in JOBS if j["id"]==x))
    detail(next(j for j in JOBS if j["id"]==job_id))
elif page == "My applications":
    st.title("My applications")
    if not saved:
        st.info("Save a role from Discover to get started.")
    for job in JOBS:
        if job["id"] in saved:
            with st.container(border=True):
                st.subheader(job["title"])
                st.caption(job["company"]+" | Deadline: "+job["deadline"])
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
