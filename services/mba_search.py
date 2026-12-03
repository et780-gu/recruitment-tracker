"""Conservative evidence gate and explainable career exploration."""
import re

MBA=r"(?:M\.?\s*B\.?\s*A\.?|master(?:'s|s)?\s+(?:degree\s+)?(?:in|of)\s+business administration)"
TERM=r"(?:(?:may|june|july)\s+\d{1,2}\s*[-–—]\s*(?:august|september)\s+\d{1,2},?\s+2027|summer\s*(?:of\s+)?2027|2027\s+summer|(?:may|june|jul(?:y)?)\s+(?:\d{1,2},?\s+)?2027\s*(?:[-–—]|through|to)\s*(?:august|september))"
def possible_internship(job):
    title=job.get("title","")
    description=job.get("description","")
    text=title+"\n"+description
    if re.search(r"\b(?:undergraduate|bachelor(?:'s)?|phd|doctoral)\s+(?:students?\s+)?only\b|\b(?:no|excluding)\s+MBA\b|\bMBA\s+(?:students?\s+)?(?:ineligible|not eligible|not accepted)\b",text,re.I):
        return None
    if re.search(r"\b(?:summer\s+(?:202[0-689]|20[3-9]\d)|(?:202[0-689]|20[3-9]\d)\s+summer|(?:fall|spring|winter)\s+2027|2027\s+(?:fall|spring|winter))\b",title,re.I):
        return None
    if not re.search(r"\b(?:interns?|internship|summer\s+associate|summer\s+analyst|associate\s+intern|co[- ]?op)\b",title,re.I):
        return None
    return True


def summer_internship_evidence(job):
    if not possible_internship(job):
        return None
    text = job.get("title", "") + "\n" + job.get("description", "")
    term = re.search(r"\b" + TERM + r"\b", text, re.I)
    return term.group(0) if term else None


def eligibility(job):
    term = summer_internship_evidence(job)
    if term is None:
        return None
    evidence = mba_evidence(job)
    return {"mba_evidence": evidence, "term_evidence": term} if evidence else None


def mba_evidence(job):
    title = job.get("title", "")
    description = job.get("description", "")
    mba=re.search(r"\b"+MBA+r"\b",title,re.I)
    mba_source=title if mba else None
    if not mba:
        # Require a qualification or enrollment context, not a reference to coworkers.
        for sentence in re.split(r"(?<=[.!?;])\s+|\n",description):
            if re.search(r"\b"+MBA+r"\b",sentence,re.I) and re.search(r"\b(?:enrolled|pursuing|candidate|student|preferred|required|eligible|currently|degree|program|qualification|graduat)\w*",sentence,re.I):
                if not re.search(r"\b(?:not|no|excluding|except)\b.{0,25}\b"+MBA,sentence,re.I):
                    mba_source=sentence.strip()
                    break
    return mba_source

MASTER = r"(?:master(?:['’]s|s)(?:\s+(?:degree|program|students?|candidates?|interns?|internship)|(?=\s+or\s+Ph\.?\s*D\b))|M\.?Sc\.?|M\.?S\.?\b(?=\s+(?:degree|program|students?|candidates?))|" + MBA + r")"
DOCTORAL = r"(?:Ph\.?\s*D\.?|doctor(?:al|ate))"


def masters_eligibility(job):
    """Return explicit master's or MBA evidence for an eligible summer internship."""
    term = summer_internship_evidence(job)
    if not term:
        return None

    title = job.get("title", "")
    description = job.get("description", "")
    text = title + "\n" + description
    master = r"\b" + MASTER + r"\b"
    doctoral = r"\b" + DOCTORAL + r"\b"
    if re.search(doctoral, title, re.I) and not re.search(master, title, re.I):
        return None
    if re.search(r"\b(?:no|excluding)\s+" + master + "|" + master + r"\s+(?:students?\s+)?(?:ineligible|not eligible|not accepted)\b", text, re.I):
        return None

    clauses = re.split(r"(?<=[.!?;])\s+|\n", description)
    for clause in clauses:
        if not re.search(doctoral, clause, re.I):
            continue
        alternatives = re.search(
            master + r".{0,45}(?:\bor\b|/).{0,20}" + doctoral
            + "|" + doctoral + r".{0,45}(?:\bor\b|/).{0,20}" + master,
            clause, re.I,
        )
        if not alternatives and re.search(r"\b(?:must|required|only|enrolled|pursuing|minimum)\b", clause, re.I):
            return None

    if re.search(master, title, re.I):
        return {"degree_evidence": title, "term_evidence": term}
    for clause in clauses:
        if re.search(master, clause, re.I) and re.search(
            r"\b(?:currently\s+(?:enrolled|pursuing)|enrolled|pursuing|must|required|eligible|welcome|accepted|only|open\s+to)\b",
            clause, re.I,
        ) and not re.search(r"\b(?:not|no|excluding|except)\b.{0,30}" + master, clause, re.I):
            return {"degree_evidence": clause.strip(), "term_evidence": term}
    return None


# Career families, role synonyms and transferable skills.
FAMILIES={
"Consulting":("consulting|consultant|advisory|transformation","problem solving|stakeholder management|market research|strategy|financial modeling"),
"Corporate strategy":("strategy intern|strategy internship|corporate strategy|strategic planning|corporate development|chief of staff|business strategy","market research|financial modeling|strategy|competitive analysis|stakeholder management"),
"Finance":("finance|fp&a|treasury|financial planning|controllership","financial modeling|forecasting|valuation|budgeting|risk analysis"),
"Investment banking":("investment banking|capital markets|mergers and acquisitions|m&a","financial modeling|valuation|due diligence|financial analysis"),
"Investment management":("asset management|investment management|private equity|venture capital|portfolio management","valuation|financial modeling|due diligence|market research|risk analysis"),
"Marketing":("marketing|brand management|consumer insights|growth|category management","customer research|segmentation|positioning|campaign|market research|analytics"),
"Product marketing":("product marketing|go.to.market|gtm|commercialization|commercial excellence","customer research|positioning|segmentation|competitive analysis|sales enablement"),
"Product management":("product management|product manager|product strategy|platform strategy|product operations","customer research|prioritization|roadmap|analytics|cross-functional"),
"Sales and partnerships":("sales|business development|partnerships|customer success|account management|channel strategy","negotiation|customer relationships|commercial strategy|sales enablement|stakeholder management"),
"Revenue operations":("revenue operations|revops|sales operations|sales strategy|pricing strategy|commercial operations","forecasting|analytics|pricing|process improvement|commercial strategy"),
"Operations":("operations intern|operations internship|business operations|operations management|program management|project management|process improvement","process improvement|project management|resource planning|analytics|cross-functional"),
"Supply chain":("supply chain|procurement|logistics|sourcing|inventory planning","forecasting|negotiation|process improvement|resource planning|analytics"),
"General management":("general management|leadership development|rotational|management development","strategy|cross-functional|stakeholder management|project management"),
"Technology":("technology strategy|digital transformation|ai strategy|it strategy|digital innovation","strategy|analytics|project management|cross-functional|prioritization"),
"Analytics":("analytics|business intelligence|decision science|data strategy","analytics|forecasting|market research|data analysis|problem solving"),
"Human resources":("human resources|people strategy|talent management|organizational development|people operations","stakeholder management|analytics|project management|change management"),
"Healthcare":("healthcare|market access|life sciences|pharmaceutical|medical affairs","market research|commercial strategy|stakeholder management|analytics"),
"Sustainability":("sustainability|esg|energy transition|climate strategy|decarbonization","strategy|risk analysis|project management|financial modeling"),
"Entrepreneurship":("entrepreneurship|venture building|innovation strategy|corporate innovation|new ventures","customer research|strategy|prioritization|market research|financial modeling"),
"Real estate":("real estate|property development|real assets|acquisitions","valuation|financial modeling|negotiation|due diligence"),
}
def hits(pattern,text):
    return [x for x in pattern.split("|") if re.search(r"\b(?:"+x+r")\b",text,re.I)]
def classify(job):
    title=job.get("title","")
    desc=job.get("description","")
    direct=[name for name,(roles,skills) in FAMILIES.items() if hits(roles,title)]
    return direct or [name for name,(roles,skills) in FAMILIES.items() if hits(roles,desc)] or ["Other MBA roles"]
def explore(job, interests):
    categories=classify(job)
    direct=sorted(set(categories)&set(interests))
    text=job.get("title","")+" "+job.get("description","")
    skills=sorted({hit for name in interests if name in FAMILIES for hit in hits(FAMILIES[name][1],text)})
    # A role must have documented skill overlap; no inferred fit percentages.
    return direct,skills


FIELDS = {
    "Consulting": {"Consulting"},
    "Investment Banking": {"Investment banking"},
    "Corporate Finance": {"Finance"},
    "Strategy": {"Corporate strategy"},
    "Marketing": {"Marketing", "Product marketing"},
    "Operations": {"Operations", "Revenue operations", "Supply chain"},
}
TARGET_FAMILIES = set().union(*FIELDS.values())


def relevant_listing(job):
    """Include relevant summer leads and MBA internships with unspecified timing."""
    if not possible_internship(job):
        return False
    title = job.get("title", "")
    description = job.get("description", "")
    if re.search(DOCTORAL, title, re.I) and not re.search(MASTER, title, re.I):
        return False
    if masters_eligibility(job):
        return True
    if re.search(r"\b(?:must|required|only)\b[^.\n]{0,70}" + DOCTORAL, description, re.I):
        return False
    return bool(mba_evidence(job) or (
        summer_internship_evidence(job) and TARGET_FAMILIES.intersection(classify(job))
    ))
