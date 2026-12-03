"""Extract searchable posting details without assuming missing requirements."""
from datetime import date, datetime
import re

UNKNOWN = "Not stated"
MONTH = r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
DATE = rf"(?:\d{{4}}-\d{{2}}-\d{{2}}|{MONTH}\s+\d{{1,2}},?\s+\d{{4}}|\d{{1,2}}\s+{MONTH}\s+\d{{4}})"
COUNTRIES = {
    "United States": r"United States(?: of America)?|USA|U\.S\.A?\.?|US",
    "United Kingdom": r"United Kingdom|UK|U\.K\.|England|Scotland|Wales|Northern Ireland",
    "Canada": r"Canada|CAN",
    "United Arab Emirates": r"United Arab Emirates|UAE",
}
US_REGIONS = set("AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY".split())
CANADIAN_REGIONS = set("AB BC MB NB NL NS NT NU ON PE QC SK YT".split())


def geography(job):
    location = job.get("location") or UNKNOWN
    places = set()
    for place in re.split(r";|\s+\|\s+|\s+/\s+", location):
        parts = [part.strip() for part in place.split(",") if part.strip()]
        if not parts or parts == [UNKNOWN]:
            continue
        country = job.get("country") or UNKNOWN
        region = parts[-1]
        explicit = next((name for name, aliases in COUNTRIES.items() if re.fullmatch(aliases, region, re.I)), None)
        if explicit:
            country = explicit
        elif len(parts) > 1 and region in US_REGIONS:
            country = "United States"
        elif len(parts) > 1 and region in CANADIAN_REGIONS:
            country = "Canada"
        elif len(parts) > 1 and region in {"France", "Germany", "India", "China", "Japan", "Australia", "Ireland", "Singapore", "Switzerland", "Netherlands", "Spain", "Italy", "Mexico", "Brazil", "Hong Kong", "South Korea", "South Africa"}:
            country = region
            explicit = region
        city = job.get("city") or (parts[0] if len(parts) > 1 or not explicit else UNKNOWN)
        if len(parts) == 1 and (explicit or re.search(r"\b(?:remote|hybrid|multiple locations|worldwide)\b", region, re.I)):
            city = UNKNOWN
        places.add((country, city))
    return places or {(job.get("country") or UNKNOWN, job.get("city") or UNKNOWN)}


def deadline(job):
    explicit = job.get("deadline") or ""
    match = re.search(
        rf"\b(?:applications?\s+(?:deadline|close[sd]?|due)|(?:apply|submit\s+your\s+application)\s+(?:by|before)|deadline)"
        rf"\s*(?::\s*|(?:is|on)\s+)?({DATE})\b",
        job.get("description", ""), re.I,
    )
    for value in (explicit, match[1] if match else ""):
        try:
            return date.fromisoformat(value)
        except ValueError:
            for pattern in ("%B %d %Y", "%b %d %Y", "%d %B %Y", "%d %b %Y"):
                try:
                    return datetime.strptime(value.replace(",", ""), pattern).date()
                except ValueError:
                    continue
    return None


def posting_details(job):
    text = job["title"] + "\n" + job.get("description", "")
    lines = re.split(r"(?<=[.!?])\s+|\n", text)

    mba_year = {"first": "First year", "1st": "First year", "second": "Second year", "2nd": "Second year"}
    year_pattern = r"\b(first|second|1st|2nd)[ -]year\s+MBA\b|\bMBA\s+(first|second|1st|2nd)[ -]year\b"
    years = {mba_year[(match[1] or match[2]).lower()] for match in re.finditer(year_pattern, text, re.I)}

    visas = {}
    for line in lines:
        if re.search(r"\b(?:no|without|not (?:offer(?:ed)?|provide[d]?|available)|(?:cannot|will not) (?:offer|provide)|does not (?:offer|provide))\b.{0,35}\bsponsorship\b|\bsponsorship\b.{0,35}\b(?:not (?:available|offered|provided)|unavailable)\b", line, re.I):
            visas["Sponsorship not offered"] = line.strip()
        elif re.search(r"\b(?:visa|employment|work visa|immigration) sponsorship (?:is )?(?:available|offered|provided)\b|\b(?:we|employer) (?:will|can) (?:offer|provide) (?:visa )?sponsorship\b", line, re.I):
            visas["Sponsorship offered"] = line.strip()
        if re.search(r"\b(?:must be|legally|required to be)\s+(?:legally\s+)?authorized to work\b|\b(?:existing\s+)?work authori[sz]ation\s+(?:is\s+)?required\b", line, re.I):
            visas["Work authorization required"] = line.strip()
        for program in ("CPT", "OPT"):
            if re.search(rf"\b{program}\b", line, re.I) and re.search(r"\b(?:accept(?:ed|s)?|eligible|welcome|supported)\b", line, re.I) and not re.search(r"\b(?:not|no|cannot|ineligible|except)\b", line, re.I):
                visas[f"{program} accepted"] = line.strip()
    if job.get("sponsorship") in {"Offered", "Not offered"} and job.get("evidence") not in {None, "", UNKNOWN}:
        visas.setdefault("Sponsorship " + job["sponsorship"].lower(), job["evidence"])
    if "Sponsorship not offered" in visas:
        visas.pop("Sponsorship offered", None)

    experience = job.get("experience") or UNKNOWN
    match = re.fullmatch(r"(\d+)(?:[–-]\d+|\+)?\s+years?", experience)
    if not match:
        required = [
            re.search(r"\b(\d+)(?:\s*[-–]\s*\d+|\+)?\s+years?\b(?:\s+of\b)?[^.!?\n]{0,45}\bexperience\b", line, re.I)
            for line in lines
            if re.search(r"\b(?:must have|minimum|at least|required|requires)\b", line, re.I)
            and not re.search(r"\b(?:preferred|nice to have|not required)\b", line, re.I)
        ]
        minimum = max((int(item[1]) for item in required if item), default=None)
    else:
        minimum = int(match[1])
    return years or {UNKNOWN}, visas, minimum, deadline(job)
