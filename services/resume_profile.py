"""Read a base resume into education, experience and skills so the student can check what was found.

Rule-based and conservative: it only copies text that is already in the resume. Anything it cannot read
cleanly, such as a missing end date, is flagged for the student to fix rather than guessed.
"""
import re

from services.resume_match import skills_in

HEADINGS = {
    "education": re.compile(r"^(education|academic background)\s*:?$", re.I),
    "experience": re.compile(r"^((work|professional|relevant)\s+)?experience\s*:?$|^employment( history)?\s*:?$", re.I),
    "skills": re.compile(r"^(skills|skills and languages|skills & languages|languages|technical skills)\s*:?$", re.I),
}
MONTH = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?"
POINT = rf"(?:{MONTH}\s+)?(?:19|20)\d{{2}}"
WHEN = re.compile(rf"(?P<when>{POINT}(?:\s*[–—-]\s*(?P<end>{POINT}|present|now|current|\?)?)?)\s*$", re.I)
BULLET = re.compile(r"^\s*[-*•▪◦‣●○■□➢►▸➤✓§\uf0b7\uf0a7\uf076\uf0d8\uf0fc]\s*(.+)$")
SPLIT = re.compile(r"\s+[·|•]\s+|\s+[–—-]\s+(?=[A-Z])|,\s+(?=[A-Z])")


def _entry(line):
    match = WHEN.search(line)
    if not match:
        return None
    head = line[: match.start()].strip(" ·|,–—-\t")
    dots = list(re.finditer(r"\s+[·|•]\s+", head))
    if dots:  # "Title, detail · Organisation": split at the last dot
        parts = [head[: dots[-1].start()].strip(), head[dots[-1].end():].strip()]
    else:
        parts = [p.strip() for p in SPLIT.split(head, maxsplit=1) if p.strip()]
    title = parts[0] if parts else head
    org = parts[1] if len(parts) > 1 else ""
    when = re.sub(r"\s*[–—-]\s*", " – ", match.group("when").strip())
    open_ended = bool(re.search(r"[–—-]\s*$", match.group("when"))) or match.group("end") == "?"
    if open_ended:
        when = when.rstrip(" –") + " – ?"
    return {"title": title, "org": org, "when": when, "detail": "", "bullets": [], "check": open_ended}


def parse(text):
    """Return {"education": [...], "experience": [...], "skills": [...]} with a check flag per entry."""
    found = {"education": [], "experience": [], "skills": []}
    section = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        heading = next((name for name, pattern in HEADINGS.items() if pattern.match(line)), None)
        if heading:
            section = heading
            continue
        if section == "skills":
            found["skills"] += [s.strip(" .") for s in re.split(r"[,;·|•]", BULLET.sub(r"\1", line)) if s.strip(" .")]
            continue
        if section in ("education", "experience"):
            bullet = BULLET.match(line)
            if bullet:
                if found[section]:
                    entry = found[section][-1]
                    entry["bullets"].append(bullet.group(1).strip())
                    entry["detail"] = entry["detail"] or bullet.group(1).strip()
                continue
            entry = _entry(line)
            if entry:
                found[section].append(entry)
    if not found["skills"]:
        found["skills"] = sorted(s.upper() if len(s) <= 3 else s[0].upper() + s[1:] for s in skills_in(text))
    found["skills"] = list(dict.fromkeys(found["skills"]))[:24]
    return found


def checks(found):
    return sum(entry["check"] for key in ("education", "experience") for entry in found[key])


def to_lines(found, section):
    if section == "skills":
        return "\n".join(found["skills"])
    rows = []
    for e in found[section]:
        rows.append(" · ".join(p for p in (e["title"], e["org"]) if p) + " · " + e["when"].replace(" – ?", " –"))
        for b in e.get("bullets") or ([e["detail"]] if e["detail"] else []):
            rows.append("- " + b)
    return "\n".join(rows)


def from_lines(found, section, text):
    """Re-read one edited section."""
    if section == "skills":
        skills = [s.strip() for s in re.split(r"[\n,;]", text) if s.strip()]
        return dict(found, skills=list(dict.fromkeys(skills))[:24])
    heading = "EDUCATION" if section == "education" else "EXPERIENCE"
    return dict(found, **{section: parse(heading + "\n" + text)[section]})
