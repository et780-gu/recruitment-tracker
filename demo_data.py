# Fictional job and alumni records; no real people or employers.
JOBS = [
    dict(id="demo-1", company="Example Consumer Co.", title="MBA Product Marketing Intern", location="Washington, DC", sponsorship="Offered", evidence="Fictional posting: visa sponsorship is available for this role.", experience="0–2 years", deadline="2027-01-15", description="Conduct customer research and develop product positioning.", url=None),
    dict(id="demo-2", company="Example Analytics Co.", title="Business Strategy Intern", location="Seattle, WA", sponsorship="Not stated", evidence="Not stated", experience="0–2 years", deadline="Not stated", description="Analyze markets and develop strategic recommendations.", url=None),
    dict(id="demo-3", company="Example Consumer Co.", title="Consumer Insights Intern", location="New York, NY", sponsorship="Not offered", evidence="Fictional posting: visa sponsorship is not available.", experience="Not stated", deadline="2027-02-01", description="Design surveys and synthesize customer insights.", url=None),
]
ALUMNI = [
    dict(name=f"Demo Alumni {i+1:03}", company=JOBS[i%len(JOBS)]["company"], role=["Marketing Manager","Strategy Associate","Research Lead"][i%3], email=f"alumni{i+1}@example.invalid")
    for i in range(150)
]
STATUSES = ["Saved","Applied","Interviewing","Offer","Rejected","Drop"]


DEMO_RESUMES = {
    "Marketing résumé": "Fictional project: Conducted customer research and translated survey findings into product positioning.",
    "Strategy résumé": "Fictional project: Analyzed markets and presented strategic recommendations for a mock expansion.",
}

DEMO_ROLE_REQUIREMENTS = {
    "demo-1": ("customer research", "product positioning"),
    "demo-2": ("analyze markets", "analyzed markets", "strategic recommendations"),
    "demo-3": ("design surveys", "synthesize customer insights"),
}
