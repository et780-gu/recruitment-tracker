"""Tailor resume wording and emphasis using only existing resume evidence."""
from dataclasses import dataclass
import re

from services.resume_match import compare_skills, skills_in

BULLET = re.compile(r"^\s*(?:[-*•▪◦‣●○■□➢►▸➤✓§\uf0b7\uf0a7\uf076\uf0d8\uf0fc]\s*)(.+)$")
FIRST_PERSON_ACTION = re.compile(
    r"^I (analyzed|built|conducted|created|developed|designed|led|managed|prepared|"
    r"presented|researched|supported|used|worked)\b", re.I,
)
WORDY_PHRASES = re.compile(r"\bin order to\b|\butilized\b", re.I)
REPLACEMENTS = {"in order to": "to", "utilized": "used"}


@dataclass(frozen=True)
class Edit:
    before: str
    after: str
    reason: str


def polish_resume(resume_text, job_description):
    """Return a plain-text draft and the reasoning for every applied change."""
    if not job_description.strip():
        raise ValueError("Choose a posting with a job description.")

    _, overlap = compare_skills(skills_in(resume_text), job_description)
    lines = resume_text.splitlines()
    edits = []
    index = 0
    while index < len(lines):
        if not BULLET.match(lines[index]):
            index += 1
            continue
        start = index
        while index < len(lines) and BULLET.match(lines[index]):
            index += 1

        original = lines[start:index]
        # Keep wrapped bullets in place when a continuation may follow.
        if index == len(lines) or not lines[index].strip():
            ranked = sorted(original, key=lambda line: -len(skills_in(line) & overlap))
            if ranked != original:
                promoted = [line for old, line in zip(original, ranked) if line != old]
                terms = sorted(set().union(*(skills_in(line) for line in promoted)) & overlap)
                edits.append(Edit(
                    "\n".join(original), "\n".join(ranked),
                    "Moved bullets that already demonstrate posting skills higher within this "
                    f"list: {', '.join(terms)}. The bullets stay in the same resume section.",
                ))
                lines[start:index] = ranked

        for position in range(start, index):
            before = lines[position]
            bullet = BULLET.match(before)
            content = bullet[1]
            direct = FIRST_PERSON_ACTION.sub(lambda match: match[1].capitalize(), content)
            concise = WORDY_PHRASES.sub(
                lambda match: REPLACEMENTS[match[0].lower()].capitalize()
                if match.start() == 0 else REPLACEMENTS[match[0].lower()],
                direct,
            )
            if concise == content:
                continue
            reasons = []
            if direct != content:
                reasons.append("Started with the existing action verb.")
            if concise != direct:
                reasons.append("Used shorter wording without changing the claim.")
            terms = sorted(skills_in(content) & overlap)
            if terms:
                reasons.append(f"Kept evidence for posting skills: {', '.join(terms)}.")
            after = before[:bullet.start(1)] + concise
            lines[position] = after
            edits.append(Edit(before, after, " ".join(reasons)))

    return "\n".join(lines), edits
