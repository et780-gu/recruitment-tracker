"""Suggestion cards for the résumé polisher, built on services.resume_polish.

Every suggestion only reorders or rewords text already in the résumé. The one exception is a
placeholder for a number, which the student must fill in before it means anything.
"""
import re

from services.resume_match import compare_skills, skills_in
from services.resume_polish import BULLET, polish_resume

NUMBER = re.compile(r"\d")
PLACEHOLDER = "[add number]"


def _plain(line):
    match = BULLET.match(line)
    return match.group(1).strip() if match else line.strip()


def suggestions(resume_text, job_description):
    """Return suggestion dicts: id, kind, title, body, before, after, block_before, block_after."""
    if not resume_text.strip() or not job_description.strip():
        return []
    _, edits = polish_resume(resume_text, job_description)
    cards = []
    for i, edit in enumerate(edits):
        if "\n" in edit.before:
            first_old, first_new = _plain(edit.before.splitlines()[0]), _plain(edit.after.splitlines()[0])
            cards.append(dict(id=f"s{i}", kind="REORDER", title="Lead with the bullet that matches this role",
                              body=edit.reason, before=first_old, after=first_new,
                              block_before=edit.before, block_after=edit.after, diff=False))
        else:
            title = "Start this bullet with an action" if "action verb" in edit.reason else "Use shorter wording"
            cards.append(dict(id=f"s{i}", kind="REWORD", title=title,
                              body=edit.reason + " Accept only if it describes your work accurately.",
                              before=_plain(edit.before), after=_plain(edit.after),
                              block_before=edit.before, block_after=edit.after, diff=True))
    posting, overlap = compare_skills(skills_in(resume_text), job_description)
    lines = resume_text.splitlines()
    for i, line in enumerate(lines[:-1]):
        if re.match(r"^\s*(skills|skills and languages|technical skills)\s*:?\s*$", line, re.I):
            row = lines[i + 1]
            items = [x.strip() for x in re.split(r"[,;·|]", row) if x.strip()]
            wanted = [x for x in items if skills_in(x) & (overlap or posting)]
            reordered = wanted + [x for x in items if x not in wanted]
            if wanted and reordered != items:
                cards.append(dict(id="k0", kind="REORDER", title="Lead your skills with what the role asks for",
                                  body="These skills appear in the posting, so a recruiter should see them first: " + ", ".join(wanted) + ".",
                                  before=", ".join(items), after=", ".join(reordered), block_before=row, block_after=", ".join(reordered), diff=False))
            break
    for line in lines:
        if BULLET.match(line) and not NUMBER.search(line) and skills_in(line) & (overlap or posting):
            text = _plain(line).rstrip(".")
            after_line = line.rstrip().rstrip(".") + f" ({PLACEHOLDER})"
            cards.append(dict(id="n0", kind="NEEDS YOUR INPUT", title="Add a number that shows scale",
                              body="A number makes this work concrete. We add a placeholder; you fill in the real figure.",
                              before=text, after=text + f" ({PLACEHOLDER})", block_before=line, block_after=after_line, diff=True))
            break
    return cards


def apply(resume_text, cards, accepted):
    """Apply accepted suggestions in order. Cards whose text no longer matches are skipped."""
    text = resume_text
    for card in cards:
        if card["id"] in accepted and card["block_before"] in text:
            text = text.replace(card["block_before"], card["block_after"], 1)
    return text


def themes(resume_text, job_description):
    """Skills the posting names, those already in the résumé first."""
    posting, matched = compare_skills(skills_in(resume_text or ""), job_description or "")
    ordered = sorted(matched) + sorted(posting - matched)
    return [(term[0].upper() + term[1:] if len(term) > 3 else term.upper(), term in matched) for term in ordered][:8]
