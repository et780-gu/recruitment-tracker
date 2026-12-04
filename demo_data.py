# Fictional demo roles and people. Some alumni records use real employer names.
JOBS = [
    dict(id="demo-1", company="Example Consumer Co.", title="MBA Product Marketing Intern", location="Washington, DC", sponsorship="Offered", evidence="Fictional posting: visa sponsorship is available for this role.", experience="0–2 years", deadline="2027-01-15", description="Conduct customer research and develop product positioning.", url=None),
    dict(id="demo-2", company="Example Analytics Co.", title="Business Strategy Intern", location="Seattle, WA", sponsorship="Not stated", evidence="Not stated", experience="0–2 years", deadline="Not stated", description="Analyze markets and develop strategic recommendations.", url=None),
    dict(id="demo-3", company="Example Consumer Co.", title="Consumer Insights Intern", location="New York, NY", sponsorship="Not offered", evidence="Fictional posting: visa sponsorship is not available.", experience="Not stated", deadline="2027-02-01", description="Design surveys and synthesize customer insights.", url=None),
]
# These are fictional people and fictional employment associations, even at real companies.
ALUMNI = [
    {"name": f"{first} {last}", "company": company}
    for first, last, company in [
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
    ]
]

SAMPLE_RESUME = (
    "Fictional MBA Student — Marketing and Analytics\n"
    "- Conducted customer research and market research.\n"
    "- Developed product positioning and segmentation for a fictional launch.\n"
    "- I used Excel, SQL, data analysis, and stakeholder management to present findings."
)
STATUSES = ["Saved","Applied","Interviewing","Offer","Rejected","Drop"]
