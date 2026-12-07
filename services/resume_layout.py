"""Lay out a whole resume for the preview, in its own order, without dropping anything.

The parser in services/resume_profile.py only keeps education, experience and skills, which
is right for matching but loses the rest of a real resume (leadership, projects, additional
information, wrapped bullet lines). The preview uses this instead: every line of the text
becomes a block, in order:

    name, contact, heading, entry (left text plus dates on the right), bullet, text
"""
import re

BULLET = re.compile(r"^\s*(?:[-*•▪◦‣●○■□➢►▸➤✓–§\uf0b7\uf0a7\uf076\uf0d8\uf0fc]|o(?=\s))\s*(.+)$")
MONTH = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?"
POINT = rf"(?:{MONTH}\s+)?(?:19|20)\d{{2}}|(?:0?[1-9]|1[0-2])/(?:19|20)\d{{2}}"
DATES = re.compile(rf"(?P<dates>(?:{POINT})(?:\s*[–—-]\s*(?:{POINT}|present|now|current|today))?|"
                   rf"(?:expected|anticipated)\s+(?:{POINT}))\s*$", re.I)
KNOWN_HEADINGS = re.compile(
    r"^(summary|profile|professional summary|objective|education|academic background|experience|work experience|"
    r"professional experience|relevant experience|employment|employment history|leadership|leadership experience|"
    r"leadership & activities|leadership and activities|activities|extracurricular activities|projects|selected projects|"
    r"skills|technical skills|skills & interests|skills and interests|skills & languages|skills and languages|"
    r"languages|certifications|certificates|awards|honors|honors & awards|honors and awards|publications|"
    r"volunteer|volunteer experience|community involvement|interests|additional|additional information|"
    r"additional experience|other|personal)\s*:?$", re.I)
CONTACT = re.compile(r"@|\+?\d[\d\s().-]{7,}\d|linkedin|github|https?://|www\.", re.I)


def _is_heading(line):
    if KNOWN_HEADINGS.match(line):
        return True
    letters = re.sub(r"[^A-Za-z]", "", line)
    words = line.split()
    return (len(letters) >= 4 and line.upper() == line and len(words) <= 5 and len(line) <= 40
            and not line.endswith((".", ",")) and not DATES.search(line) and not CONTACT.search(line))


def _split_right(line):
    """'Company      City, ST' or 'Title   Jan 2020 – Present' -> (left, right)."""
    match = DATES.search(line)
    if match and match.start() > 0:
        left = line[: match.start()].rstrip(" ·|,–—-\t")
        if left:
            return left, re.sub(r"\s*[–—-]\s*", " – ", match.group("dates").strip())
    parts = re.split(r"\t+|\s{3,}", line.strip())
    if len(parts) == 2 and all(parts) and len(parts[1]) <= 40:
        return parts[0], parts[1]
    return None


def blocks(text):
    lines = [re.sub(r"\s+$", "", l) for l in str(text or "").splitlines()]
    lines = [l for l in lines if l.strip()]
    out = []
    if not lines:
        return out
    out.append({"kind": "name", "text": lines[0].strip()})
    i = 1
    while i < len(lines) and len(out) < 4 and not _is_heading(lines[i].strip()) and (
            CONTACT.search(lines[i]) or "|" in lines[i] or "·" in lines[i]):
        out.append({"kind": "contact", "text": lines[i].strip()})
        i += 1
    section = ""
    for raw in lines[i:]:
        line = raw.strip()
        bullet = BULLET.match(line)
        if bullet and not _is_heading(line):
            out.append({"kind": "bullet", "text": bullet.group(1).strip(), "section": section})
            continue
        if _is_heading(line):
            section = line.rstrip(":").strip()
            out.append({"kind": "heading", "text": section.upper(), "section": section})
            continue
        prev = out[-1]
        split = _split_right(line)
        # A wrapped bullet line: continues the previous bullet unless it looks like a new entry.
        if prev["kind"] == "bullet" and not split and (line[:1].islower() or not prev["text"].rstrip().endswith((".", ":", ";", "!", "?"))):
            prev["text"] = prev["text"].rstrip() + " " + line
            continue
        if split:
            out.append({"kind": "entry", "text": split[0], "right": split[1], "section": section})
        else:
            out.append({"kind": "text", "text": line, "section": section})
    return out
