"""Alumni for the People and Jobs pages.

Real records live in the team's private Google Sheet ("AI Internship Assistant: Alumni
database", tab People), filled by the read-only LinkedIn collector. The app reads it with
a Google service account whose key sits in Streamlit secrets, so nothing personal is ever
committed to this public repo. Without those secrets, or if the sheet is empty, the app
falls back to the labelled fictional demo alumni.

Streamlit secrets (Settings > Secrets on Streamlit Cloud):

    [alumni_sheet]
    spreadsheet_id = "<the sheet's id from its URL>"

    [gcp_service_account]
    # paste every field of the service account's JSON key here
"""
import logging
import re

FIELDS = ("id", "name", "company", "title", "location", "school", "program", "class_year",
          "relation", "profile_url", "source", "found_on", "status")
SCOPES = ("https://www.googleapis.com/auth/spreadsheets.readonly",)


def from_rows(values):
    """Sheet values (header row first) -> person records the pages understand."""
    if not values:
        return []
    header = [str(h).strip().lower() for h in values[0]]
    people, seen = [], set()
    for raw in values[1:]:
        row = {key: str(raw[i]).strip() if i < len(raw) else "" for i, key in enumerate(header)}
        name, company = row.get("name", ""), row.get("company", "")
        if not name or not company or row.get("status", "").lower() in ("removed", "hidden"):
            continue
        url = row.get("profile_url", "")
        if url and not re.match(r"^https://([a-z]{2,3}\.)?linkedin\.com/in/[^\s]+$", url, re.I):
            url = ""  # only ever link to a LinkedIn profile
        key = url.lower() or (name.casefold(), company.casefold())
        if key in seen:
            continue
        seen.add(key)
        program = row.get("program", "")
        year = row.get("class_year", "")
        cls = " ".join(x for x in (program, f"'{year[-2:]}" if year[-2:].isdigit() else year) if x) or row.get("relation", "")
        people.append({"name": name, "company": company, "role": row.get("title", "") or row.get("relation", "") or "Contact",
                       "cls": cls, "url": url, "relation": row.get("relation", ""), "location": row.get("location", ""),
                       "school": row.get("school", ""), "real": True})
    return people


def fetch(spreadsheet_id, service_account_info, worksheet="People"):
    """Read the People tab with a read-only service account (google-auth is imported only here)."""
    from google.oauth2.service_account import Credentials
    from google.auth.transport.requests import AuthorizedSession
    creds = Credentials.from_service_account_info(dict(service_account_info), scopes=SCOPES)
    url = f"https://sheets.googleapis.com/v4/spreadsheets/{spreadsheet_id}/values/{worksheet}!A1:M"
    res = AuthorizedSession(creds).get(url, timeout=20)
    res.raise_for_status()
    return res.json().get("values", [])


def load(secrets):
    """(people, source). source is "sheet" for real records, "demo" for the fictional fallback."""
    from demo_data import ALUMNI
    try:
        sheet = secrets.get("alumni_sheet") if secrets else None
        account = secrets.get("gcp_service_account") if secrets else None
        if sheet and account and sheet.get("spreadsheet_id"):
            people = from_rows(fetch(sheet["spreadsheet_id"], account, sheet.get("worksheet", "People")))
            if people:
                return people, "sheet"
    except Exception as exc:  # never break the app over the alumni sheet
        logging.warning("Alumni sheet not read: %s", type(exc).__name__)
    return [dict(p, real=False) for p in ALUMNI], "demo"
