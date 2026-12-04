"""Résumé: manage fictional résumés and polish one for a posting (from the original My résumés page)."""
from hashlib import sha256

import streamlit as st

from demo_data import SAMPLE_RESUME
from services.employer_names import display_employer
from services.presentation import badges, kicker
from services.resume_match import extract_text, skills_in
from services.resume_polish import polish_resume
from storage import set_task
from views.context import ctx, go, legacy_jobs


def render():
    c = ctx()
    student, personal, active = c.student, c.personal, c.active_resumes
    kicker("Résumé polisher")
    st.title("Tailor your résumé")
    st.caption("Use fictional résumés only (PDF, DOCX or TXT, up to 2 MB). Files stay in this app session and are never sent to an AI provider. "
               "Suggestions only reorder or reword what your résumé already says.")

    left, right = st.columns([1, 1.6], gap="large")
    with left, st.container(border=True, key="card-resumes"):
        st.subheader("Your résumés")
        uploads = st.file_uploader("Upload résumés", type=["pdf", "docx", "txt"], accept_multiple_files=True, key="uploads-" + student)
        a, b = st.columns(2)
        if a.button("Add selected files", disabled=not uploads, use_container_width=True):
            for upload in uploads:
                data = upload.getvalue()
                try:
                    text = extract_text(upload.name, data)
                except ValueError as error:
                    st.warning(f"{upload.name}: {error}")
                    continue
                except Exception:
                    st.warning(f"{upload.name}: Could not read this file. Try a text-based PDF, DOCX or TXT.")
                    continue
                personal[upload.name] = {"data": data, "skills": skills_in(text)}
                active.setdefault(student, upload.name)
            st.rerun()
        if b.button("Use sample résumé", use_container_width=True):
            sample = "Fictional MBA sample.txt"
            personal[sample] = {"data": SAMPLE_RESUME.encode("utf-8"), "skills": skills_in(SAMPLE_RESUME)}
            active[student] = sample
            st.session_state.pop("match-resume-" + student, None)
            st.rerun()
        if personal:
            names = list(personal)
            current = active.get(student)
            selected = st.selectbox("Résumé used for matching", names, index=names.index(current) if current in personal else 0, key="match-resume-" + student)
            if active.get(student) != selected:
                active[student] = selected
                st.rerun()
            badges(*[(s, "") for s in sorted(personal[selected]["skills"])][:12])
            for name, record in list(personal.items()):
                n, dl, rm = st.columns([3, 1.2, 1.2], vertical_alignment="center")
                n.caption(name)
                dl.download_button("Download", record["data"], file_name=name, key="download-" + name, use_container_width=True)
                if rm.button("Remove", key="remove-" + name, use_container_width=True):
                    del personal[name]
                    st.session_state.pop("resume-polish-result", None)
                    if active.get(student) == name:
                        active.pop(student, None)
                    st.rerun()
            if st.button("See matching roles", use_container_width=True):
                go("jobs")
        else:
            st.caption("No résumés yet. Upload one or use the sample.")

    with right, st.container(border=True, key="card-polish"):
        st.subheader("Polish for a job")
        st.caption("Choose a résumé and a posting. Review each suggested edit before using the plain-text draft.")
        documents = {("saved", name): (name, record["data"]) for name, record in personal.items()}
        documents.update({("upload", i): (u.name, u.getvalue()) for i, u in enumerate(uploads or [])})
        postings = {job["id"]: job for job in c.jobs if job.get("description", "").strip()}
        postings.update({job["id"]: job for job in legacy_jobs(c) if job["id"] in c.saved and job.get("description", "").strip()})
        job_key = "polish-job-" + student
        if st.session_state.get(job_key) not in postings:
            st.session_state.pop(job_key, None)
        d, j = st.columns(2)
        document = d.selectbox("Résumé to polish", list(documents), index=0 if documents else None,
                               format_func=lambda key: documents[key][0] + (" · upload" if key[0] == "upload" else ""),
                               placeholder="Upload or select a résumé", key="polish-document-" + student)
        job_id = j.selectbox("Target job", sorted(postings, key=lambda k: (k not in c.saved, postings[k]["title"].casefold())),
                             index=None, placeholder="Choose a posting",
                             format_func=lambda k: f"{postings[k]['title']} · {display_employer(postings[k])}" + (" · saved" if k in c.saved else ""),
                             key=job_key)
        target = postings.get(job_id)
        result_key = "resume-polish-result"
        inputs = None
        if document in documents and target:
            filename, data = documents[document]
            description = target["description"]
            inputs = (student, filename, sha256(data).digest(), job_id, sha256(description.encode()).digest())
            with st.expander("Target job description"):
                st.text(description)
        if st.button("Polish résumé", type="primary", disabled=inputs is None, use_container_width=True):
            st.session_state.pop(result_key, None)
            try:
                source_text = extract_text(filename, data)
            except ValueError as error:
                st.warning(str(error))
            except Exception:
                st.warning("Could not read this file. Try a text-based PDF, DOCX or TXT.")
            else:
                st.session_state[result_key] = (inputs, *polish_resume(source_text, description))
                set_task(student, c.week, "wed", True)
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
            st.download_button("Download polished résumé (.txt)", polished, "polished-resume.txt", mime="text/plain", use_container_width=True)
