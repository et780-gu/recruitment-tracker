"""Landing page (canvas page "v3 · New landing page"). The three numbers and the employer strip are live;
the small product pictures use example data, as in the design."""
from collections import Counter
from datetime import datetime
import re
from zoneinfo import ZoneInfo

from services.employer_names import display_employer
from services.presentation import _logo_data
from views import ui
from views.brand import wave
from views.context import ctx
from views.shared import logo_html

DONE = {"box": "#2B4CFF", "border": "1px solid #2B4CFF", "fg": "#5B5F6A", "strike": "line-through"}
OPEN = {"box": "#FFFFFF", "border": "1.5px solid #CFCCC4", "fg": "#0B0D12", "strike": "none"}
WEEK = [dict(day="MON", title="Send 3 LinkedIn notes", **DONE), dict(day="TUE", title="Review 5 new roles", **DONE),
        dict(day="WED", title="Tailor your resume", **OPEN), dict(day="THU", title="Book chats with anyone who replied", **OPEN),
        dict(day="FRI", title="Apply to your top 2", **OPEN)]
GOALS = [{"label": "Coffee chats", "value": "1 / 3", "pct": "33%"}, {"label": "Roles reviewed", "value": "5 / 10", "pct": "50%"},
         {"label": "Resumes tailored", "value": "0 / 1", "pct": "0%"}]
ON = {"bg": "#0B0D12", "fg": "#FFFFFF", "border": "1px solid #0B0D12"}
OFF = {"bg": "#FFFFFF", "fg": "#0B0D12", "border": "1px solid #D6D4CD"}
PILLS = [dict(label="Fintech", **ON), dict(label="Energy and cleantech", **OFF), dict(label="Strategy and BizOps", **ON),
         dict(label="New York", **ON), dict(label="DC area", **OFF)]
PLAN = [{"day": "MON", "title": "Message 3 alumni", "time": "30 min", "border": "1px solid #E3E1DB"},
        {"day": "WED", "title": "Tailor your resume for your top role", "time": "45 min", "border": "1px solid #E3E1DB"},
        {"day": "FRI", "title": "Apply to your top 2 roles", "time": "1 hr", "border": "none"}]
REASONS = [{"icon": "✓", "bg": "#DCE3FF", "fg": "#1A34C8", "text": "Matches strategy and BizOps"},
           {"icon": "✓", "bg": "#DCE3FF", "fg": "#1A34C8", "text": "In New York"},
           {"icon": "!", "bg": "#FBEBDD", "fg": "#8A4A12", "text": "Sponsorship not stated: check the posting"}]
STAGES = [{"name": "Suggested", "count": 2}, {"name": "Note sent", "count": 1}, {"name": "Replied", "count": 1}, {"name": "Booked", "count": 0}]
TRUST = [{"title": "Sponsorship only when stated", "body": "The label appears only when the employer’s own wording says so, and that wording sits next to it."},
         {"title": "“Not stated” means not stated", "body": "When a posting leaves a detail out, the list says so instead of guessing."},
         {"title": "You send everything", "body": "You approve each resume edit, and you send every message and application yourself."}]
TZ = ZoneInfo("America/New_York")


def has_logo(company):
    return bool(_logo_data(re.sub(r"[^a-z0-9]+", "-", company.lower()).strip("-")))


def refreshed(published_at):
    try:
        when = datetime.fromisoformat(str(published_at)).astimezone(TZ)
    except (TypeError, ValueError):
        return "Not stated"
    return f"{when:%b} {when.day}"


def page_html(c):
    counts = Counter(display_employer(job) for job in c.jobs)
    counts.pop("Not stated", None)
    named = [name for name, _ in counts.most_common()]
    shown = [name for name in named if has_logo(name)] or named
    row = [{"name": name, "logo": logo_html(name, 28), "count": f"{counts[name]} open listing{'s' if counts[name] != 1 else ''}"}
           for name in shown]
    if c.uid:
        start = ({"page": "dashboard", "label": "Open my dashboard"} if (c.profile or {}).get("onboarded")
                 else {"page": "upload", "label": "Continue setup"})
    else:
        start = {"page": "register", "label": "Get started"}
    return ui.render("landing", start=start, signedOut=not c.uid, week=WEEK, goals=GOALS, employerRow=row + row,
                     listings=len(c.jobs), employers=len(named), refreshed=refreshed(c.published_at), pills=PILLS,
                     planRows=PLAN, reasons=REASONS, stages=STAGES, trust=TRUST, waveHero=wave("hero"),
                     footnote="Public job postings; alumni details for signed-in users only." if c.alumni_real else "Public job postings; fictional alumni.")


def render():
    c = ctx()
    ui.screen(page_html(c), key="landing", on_event=handle)


def handle(event):
    if event.get("act") == "nav" and event.get("arg"):
        ui.nav(event["arg"])
