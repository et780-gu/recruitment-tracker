"""Display names only. Preserve original source and stable job IDs."""
import re
from urllib.parse import urlsplit

# Explicit aliases for employer-owned career domains and known ATS tenants.
DOMAINS = {
    "careers.landolakesinc.com": "Land O'Lakes", "careers.walmart.com": "Walmart",
    "search-careers.gm.com": "General Motors", "corporate.target.com": "Target",
    "www.pepsicojobs.com": "PepsiCo", "jobs.intuit.com": "Intuit",
    "careers.mckesson.com": "McKesson", "jj.wd5.myworkdayjobs.com": "Johnson & Johnson",
    "www.careers.jnj.com": "Johnson & Johnson", "careers.withwaymo.com": "Waymo",
    "jobs.kenvue.com": "Kenvue", "www.jobs-ups.com": "UPS", "careers.amgen.com": "Amgen",
    "medtronic.wd1.myworkdayjobs.com": "Medtronic", "jobs.bostonscientific.com": "Boston Scientific",
    "careers.mars.com": "Mars", "jobs.colgate.com": "Colgate-Palmolive",
    "careers.humana.com": "Humana", "humana.wd5.myworkdayjobs.com": "Humana",
    "careers.danone.com": "Danone", "amazon.jobs": "Amazon", "www.amazon.jobs": "Amazon",
    "careers.cargill.com": "Cargill", "jobs.whirlpool.com": "Whirlpool",
    "www.accenture.com": "Accenture", "www.alixpartners.com": "AlixPartners",
    "www.bain.com": "Bain & Company", "jobs.nvidia.com": "NVIDIA",
    "nvidia.wd5.myworkdayjobs.com": "NVIDIA", "koch.avature.net": "Koch",
    "careers.adobe.com": "Adobe", "careers.keurigdrpepper.com": "Keurig Dr Pepper",
    "wsfsbank.wd1.myworkdayjobs.com": "WSFS Bank", "pipersandler.wd501.myworkdayjobs.com": "Piper Sandler",
    "careers-harpercollins.icims.com": "HarperCollins", "careers.fedex.com": "FedEx",
    "careers.marzetticompany.com": "The Marzetti Company", "www.rubrik.com": "Rubrik",
    "careers.servicenow.com": "ServiceNow", "careers.hpe.com": "Hewlett Packard Enterprise",
    "careers.thecampbellscompany.com": "The Campbell's Company", "jobs.danaher.com": "Danaher",
    "careers.formlabs.com": "Formlabs", "jobs.kraftheinz.com": "Kraft Heinz",
    "www.vanguardjobs.com": "Vanguard", "vanguard.wd5.myworkdayjobs.com": "Vanguard",
    "www.goldmansachs.com": "Goldman Sachs", "jobs.gsk.com": "GSK",
    "careers.precisiongroupcompanies.com": "Precision Medicine Group", "careers.bms.com": "Bristol Myers Squibb",
    "corporate.dow.com": "Dow", "www.deshaw.com": "D. E. Shaw Group",
    "www.edisoncareers.com": "Southern California Edison",
}
TENANTS = {"momentumcompany3":"Momentum","gofundme":"GoFundMe","zoox":"Zoox","fanaticscollectibles":"Fanatics Collectibles",
           "pimcareers":"PIMCO","formlabsinternships":"Formlabs","precisionmedicinegroup":"Precision Medicine Group",
           "precisionaq":"Precision AQ","generalmatter":"General Matter","c3ascend":"C3 Ascend"}
# One name per employer, so its logo, alumni and counts line up.
ALIASES = {"NewYork-Presbyterian Hospital": "NewYork-Presbyterian"}
KNOWN_NAMES = set(DOMAINS.values()) | set(TENANTS.values()) | {
    "Google","Macy's","Vertiv","Capital One","Medline Industries","OC&C Strategy Consultants USA Inc.",
    "Guardian","NewYork-Presbyterian","NewYork-Presbyterian Hospital","Kemps","Sandisk","PwC",
}

ATS_HOSTS = {"job-boards.greenhouse.io", "boards.greenhouse.io", "jobs.lever.co", "jobs.ashbyhq.com"}


def pretty_slug(slug):
    """duetti -> Duetti, clean-energy-co -> Clean Energy Co (board slugs are lower case)."""
    return re.sub(r"[-_]+", " ", slug).strip().title()


def display_employer(job):
    name = _display_employer(job)
    return ALIASES.get(name, name)


def _display_employer(job):
    raw = str(job.get("company") or "").strip()
    host = (urlsplit(job.get("url") or "").hostname or "").lower()
    if host in DOMAINS:
        return DOMAINS[host]
    if raw.lower() in TENANTS:
        return TENANTS[raw.lower()]
    ats = host in ATS_HOSTS
    if ats:
        tenant = urlsplit(job["url"]).path.strip("/").split("/")[0].lower()
        if tenant in TENANTS:
            return TENANTS[tenant]
    # Direct-feed records already have employer names rather than source domains.
    if raw and raw.lower() not in {"not stated","verify employer on source"} and "." not in raw and raw.lower() != host and re.fullmatch(r"[\w &’'(),/-]+",raw):
        return pretty_slug(raw) if raw == raw.lower() else raw
    # A public ATS board URL names its employer: jobs.lever.co/<employer>/...
    if ats and tenant and re.fullmatch(r"[a-z0-9][a-z0-9_-]{1,60}", tenant):
        return pretty_slug(tenant)
    title = str(job.get("title") or "")
    # Third-party hosts are not employers. Only accept explicit names in posting titles.
    for name in sorted(KNOWN_NAMES, key=len, reverse=True):
        n = re.escape(name)
        if re.search(r"(?:\bat\s+|\bwith\s+|@\s*|[|–—]\s+| - )"+n+r"(?=\s*(?:[|–—-]|$|Careers\b))|^"+n+r"\s+(?:[-–—]|2027\b|MBA\b)|\b"+n+r"\s+Careers\b",title,re.I):
            return name
    # Job-board titles such as "Role @ Employer | Board name".
    named = re.search(r"@\s*([A-Z0-9][\w&.,’' -]{1,48}?)\s*(?:[|–—]|$)", title)
    if named and named[1].strip().lower() not in {"not stated"}:
        return named[1].strip()
    return "Not stated"
