# Fictional demo roles and people. Some alumni records use real employer names.
JOBS = [
    dict(id="demo-1", company="Example Consumer Co.", title="MBA Product Marketing Intern", location="Washington, DC", sponsorship="Offered", evidence="Fictional posting: visa sponsorship is available for this role.", experience="0–2 years", deadline="2027-01-15", description="Conduct customer research and develop product positioning.", url=None),
    dict(id="demo-2", company="Example Analytics Co.", title="Business Strategy Intern", location="Seattle, WA", sponsorship="Not stated", evidence="Not stated", experience="0–2 years", deadline="Not stated", description="Analyze markets and develop strategic recommendations.", url=None),
    dict(id="demo-3", company="Example Consumer Co.", title="Consumer Insights Intern", location="New York, NY", sponsorship="Not offered", evidence="Fictional posting: visa sponsorship is not available.", experience="Not stated", deadline="2027-02-01", description="Design surveys and synthesize customer insights.", url=None),
]
# These are fictional people and fictional employment associations, even at real companies.
_CLASSES = ["MBA '24", "MSF '23", "MBA '22", "MBA '23", "MSBA '25", "MBA '21"]
_ROLES = ["Senior Associate", "Analyst", "Product Manager", "Strategy Manager", "Operations Manager", "Associate", "Senior Analyst"]
ALUMNI = [
    {"name": f"{first} {last}", "company": company, "cls": _CLASSES[i % len(_CLASSES)], "role": _ROLES[i % len(_ROLES)]}
    for i, (first, last, company) in enumerate([
        ("Avery", "Cedarvale", "Johnson & Johnson"),
        ("Jordan", "Meadowridge", "Johnson & Johnson"),
        ("Morgan", "Larkhaven", "Johnson & Johnson"),
        ("Casey", "Brookmere", "Colgate-Palmolive"),
        ("Taylor", "Pinecross", "Colgate-Palmolive"),
        ("Cameron", "Ashwell", "General Motors"),
        ("Riley", "Baygrove", "General Motors"),
        ("Quinn", "Lakecroft", "Amazon"),
        ("Reese", "Woodmere", "Amazon"),
        ("Drew", "Elmridge", "Waymo"),
        ("Sage", "Birchford", "PepsiCo"),
        ("Blair", "Fernwick", "Formlabs"),
        ("Alex", "Hillmere", "Robinhood"),
        ("Skyler", "Foxridge", "GoFundMe"),
        ("Rowan", "Fieldmere", "Example Consumer Co."),
        ("Jamie", "Oakcross", "Example Analytics Co."),
    ])
]

SAMPLE_RESUME = (
    "Fictional MBA Student — Marketing and Analytics\n"
    "- Conducted customer research and market research.\n"
    "- Developed product positioning and segmentation for a fictional launch.\n"
    "- I used Excel, SQL, data analysis, and stakeholder management to present findings."
)
# A fuller fictional résumé for the onboarding "use the sample" path. Every detail is invented.
SAMPLE_RESUME_FULL = """Alex Rivera (fictional sample)
alex.rivera@school.edu · New York, NY

EDUCATION
MBA · Georgetown McDonough · May 2027
BA, Economics · State University · 2018

EXPERIENCE
MBA Fellow · Student Venture Fund · 2025 – present
- Screen early-stage deals and write investment memos
Senior Analyst, Strategy and Operations · Northwind Advisors · 2021 – 2025
- Led market-entry and pricing analysis for fintech and payments clients
- I used Excel and SQL to build market sizing models in order to support pricing decisions
Analyst, Corporate Finance · Contoso Bank · 2018 –
- Built financial modeling templates and supported budgeting for two business units

SKILLS
Financial modeling, Market sizing, Due diligence, SQL, Excel, Stakeholder management, Spanish (fluent)
"""
STATUSES = ["Saved","Applied","Interviewing","Offer","Rejected","Drop"]
