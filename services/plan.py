"""Weekly plan, outreach drafts and explainable role ranking.

Pure functions with no Streamlit dependency, so they can be unit tested.
Ranking reuses the existing evidence: career categories (services.mba_search),
resume skill overlap (services.resume_match) and stated work authorization
(services.job_filters). Nothing here invents posting facts.
"""
from datetime import date, timedelta
import re

from services.mba_search import explore
from services.resume_match import compare_skills

DEFAULT_GOALS = {
    "chats": 3,
    "roles": 10,
    "hours": "5–8",
    "interests": [],
    "industries": [],
    "functions": [],
    "locations": [],
    "sponsorship": "Prefer not to say",
    "contact_first": "Alumni from my school",
}
HOURS = ["2–4", "5–8", "9+"]
ROLE_COUNTS = [5, 10, 20, 30]
SPONSORSHIP = ["Yes", "No", "Prefer not to say"]
CONTACT_FIRST = ["Alumni from my school", "Anyone in my target roles"]
LOCATIONS = {
    "New York": r"new york|\bny\b|nyc|brooklyn",
    "DC area": r"washington|\bdc\b|arlington|virginia|maryland|mclean",
    "SF Bay Area": r"san francisco|palo alto|menlo park|san jose|bay area|mountain view|oakland|sunnyvale|foster city",
    "Boston": r"boston|cambridge|somerville",
    "Chicago": r"chicago",
    "Remote": r"remote",
}

# Personalize screen: role functions map onto the existing career families used for matching.
FUNCTIONS = {
    "Strategy and BizOps": ["Corporate strategy", "General management", "Consulting"],
    "Investing and VC": ["Investment management", "Entrepreneurship"],
    "Product management": ["Product management", "Product marketing"],
    "Finance and corp dev": ["Finance", "Investment banking"],
    "Operations": ["Operations", "Supply chain", "Revenue operations"],
    "Marketing": ["Marketing", "Product marketing"],
    "Data and analytics": ["Analytics", "Technology"],
}
INDUSTRIES = {
    "Fintech": r"fintech|payments?\b|financial technology|brokerage|crypto|digital bank",
    "Venture capital": r"venture capital|\bvc\b|venture fund|early-stage investing",
    "Energy and cleantech": r"energy|clean ?tech|solar|renewable|climate|battery|grid\b|decarboni",
    "Consumer tech": r"consumer|e-?commerce|marketplace|direct-to-consumer",
    "Consulting": r"consult",
    "Investment banking": r"investment bank|m&a\b|capital markets",
    "Healthcare": r"health|medical|pharma|biotech|clinical|life sciences",
    "Industrial and manufacturing": r"manufactur|industrial|automotive|aerospace|factory",
}


def interests_for(functions):
    """Career families behind the chosen role functions, in a stable order."""
    return list(dict.fromkeys(f for name in functions for f in FUNCTIONS.get(name, [])))


def industry_match(job, industries):
    text = " ".join(str(job.get(k) or "") for k in ("title", "company", "description"))
    return [name for name in industries if re.search(INDUSTRIES[name], text, re.I)]


STAGES = ["suggested", "sent", "replied", "booked", "met"]
STAGE_NAMES = {"suggested": "Suggested", "sent": "Note sent", "replied": "Replied", "booked": "Chat booked", "met": "Met"}
NEXT_ACTION = {"suggested": "Mark note sent", "sent": "Mark as replied", "replied": "Mark chat booked", "booked": "Mark as met"}
MESSAGE_KIND = {
    "suggested": "LinkedIn connection note",
    "sent": "Follow-up message",
    "replied": "Reply to book a time",
    "booked": "Chat prep questions",
    "met": "Thank-you note",
}


def week_start(today=None):
    today = today or date.today()
    return today - timedelta(days=today.weekday())


def week_key(today=None):
    return week_start(today).isoformat()


def time_needed(goals):
    """Rough minutes per week: 45 per chat, 6 per role reviewed, 45 for one tailored resume."""
    return goals["chats"] * 45 + goals["roles"] * 6 + 45


def fits_time(goals):
    cap = {"2–4": 240, "5–8": 480, "9+": 900}[goals["hours"]]
    return time_needed(goals) <= cap


def weekly_plan(goals, top_role=None, contact_names=()):
    chats = goals["chats"]
    first = goals["roles"] - goals["roles"] // 2
    names = ", ".join(contact_names) or "Suggestions are on the People page"
    return [
        {"id": "mon", "day": "Mon", "title": f"Send {chats} LinkedIn note{'s' if chats != 1 else ''}", "detail": names, "minutes": 5 * max(chats, 1), "page": "people"},
        {"id": "tue", "day": "Tue", "title": f"Review {first} new roles", "detail": "Save the ones worth applying to", "minutes": 30, "page": "jobs"},
        {"id": "wed", "day": "Wed", "title": "Tailor your resume", "detail": top_role or "Pick a saved role", "minutes": 45, "page": "resume"},
        {"id": "thu", "day": "Thu", "title": "Book chats with anyone who replied", "detail": "A follow-up note is ready for anyone who hasn't", "minutes": 10, "page": "people"},
        {"id": "fri", "day": "Fri", "title": f"Review {goals['roles'] - first} more roles and apply to your top 2", "detail": "Track each application as you go", "minutes": 60, "page": "tracker"},
    ]


def message(stage, person, company, student="", school="my school", focus="MBA", goal="internships"):
    first = (person or "").split()[0] if (person or "").strip() else "there"
    me = (student or "").split()[0] if (student or "").strip() else "[your name]"
    if stage == "suggested":
        return (f"Hi {first}, I'm an MBA student at {school} recruiting for {focus} {goal}. "
                f"Your work at {company} stood out to me. Would you be open to a 15-minute chat? Thank you, {me}")
    if stage == "sent":
        return (f"Hi {first}, following up on my note from earlier this week. I'd value 15 minutes to hear "
                f"about your path at {company}, whenever suits you. Thank you, {me}")
    if stage == "replied":
        return (f"Thanks so much, {first}. Would Tuesday or Thursday afternoon next week work for a 20-minute "
                f"call? I can send an invite for whichever suits you.")
    if stage == "booked":
        return (f"1. How did you move into your role at {company}?\n"
                "2. What do strong candidates show in interviews?\n"
                "3. Who else would you suggest I speak with?")
    return (f"Hi {first}, thank you again for your time. Your advice was really helpful, and I'll follow up "
            f"on the people you suggested. Best, {me}")


def location_match(job, places, goals):
    """Return the first goal location the posting names, or None. Unknown stays unknown."""
    text = " ".join([job.get("location", "")] + [city for _, city in places])
    for name in goals.get("locations", []):
        if re.search(LOCATIONS[name], text, re.I):
            return name
    return None


def score(job, entry, goals, resume_skills=None):
    """Explainable fit for one job. entry is the search_index metadata record."""
    reasons, points = [], 0
    interests = goals.get("interests", [])
    direct, transferable = explore(job, interests) if interests else ([], [])
    if direct:
        points += 3
        reasons.append((True, "Matches your career interests: " + ", ".join(direct)))
    elif transferable:
        points += 1
        reasons.append((True, "Transferable skills: " + ", ".join(transferable[:3])))
    elif interests:
        reasons.append((False, "Outside your career interests"))
    if resume_skills is not None:
        posting, matched = compare_skills(resume_skills, job.get("description", ""))
        if posting:
            share = len(matched) / len(posting)
            points += 2 if share >= 0.5 else 1 if matched else 0
            reasons.append((bool(matched), f"Your resume shows {len(matched)} of {len(posting)} skills the posting names"))
    industries = industry_match(job, goals.get("industries", []))
    if industries:
        points += 1
        reasons.append((True, "In your industries: " + ", ".join(industries)))
    place = location_match(job, entry["places"], goals)
    if place:
        points += 1
        reasons.append((True, "In one of your locations: " + place))
    elif goals.get("locations"):
        known = job.get("location") and job.get("location") != "Not stated"
        reasons.append((False, f"Outside your locations ({job['location']})" if known else "Location not stated in the posting"))
    visas = entry["details"][1]
    if goals.get("sponsorship") == "Yes" and visas:
        if "Sponsorship offered" in visas:
            points += 1
            reasons.append((True, "The posting states sponsorship is offered"))
        elif "Sponsorship not offered" in visas:
            points -= 2
            reasons.append((False, "The posting states sponsorship is not offered"))
    label = "Strong fit" if points >= 4 else "Good fit" if points >= 2 else "Possible fit" if points >= 1 else "Stretch"
    return points, label, reasons


def rank(jobs, metadata, goals, resume_skills=None):
    rows = []
    for job in jobs:
        points, label, reasons = score(job, metadata[job["id"]], goals, resume_skills)
        rows.append((points, job, label, reasons))
    rows.sort(key=lambda r: (-r[0], r[1]["title"].casefold()))
    return [(job, label, reasons) for _, job, label, reasons in rows]
