"""Readable job descriptions and titles from posting text.

Feed descriptions (Greenhouse, Lever, Ashby) are already plain text. Web-search leads carry
the whole page as markdown, including share buttons, icon names (``*place*``), images and
escaped characters, so they need tidying before a student reads them.
"""
import html
import re

BOILERPLATE = re.compile(
    r"^(?:copy link|email a friend|share(?: this)?(?: job)?|apply(?: now| for this job)?|save(?: job)?|sign in|log in|"
    r"back to (?:search|jobs|results)|skip to (?:main )?content|print|show more|view all jobs|similar jobs|"
    r"accept(?: all)? cookies|cookie settings|learn more|read more)\b.{0,30}$", re.I)
ICON = re.compile(r"\*[a-z]+(?:\\?_[a-z]+)*\*")          # Material icon names such as *bar\_chart*
ESCAPE = re.compile(r"\\([_*.\-#()\[\]!>+`~|])")          # markdown escapes such as 1\. or corporate\_fare


def _norm(text):
    return re.sub(r"[^a-z0-9]+", " ", text.casefold()).strip()


def paragraphs(description, title="", limit=6000):
    """Plain paragraphs (bullets as "• item"), page clutter removed, about `limit` characters at most."""
    text = html.unescape(str(description or "")[: limit * 3]).replace("\xa0", " ")
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)        # images
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)     # links -> their text
    text = ICON.sub("", text)
    text = ESCAPE.sub(r"\1", text)
    title_key = _norm(title)
    out, total = [], 0
    for block in re.split(r"\n\s*\n", text):
        current = []
        for raw in block.splitlines():
            line = raw.strip()
            heading = bool(re.match(r"#{1,6}\s", line))
            bullet = bool(re.match(r"[-*•]\s+|\d+[.)]\s+", line))
            line = re.sub(r"^#{1,6}\s*|^[-*•]\s+", "", line)
            line = re.sub(r"[*_]{2,}|`", "", line).strip(" *_")
            if not line or BOILERPLATE.match(line) or line.startswith("Not stated"):
                continue
            key = _norm(line)
            if title_key and (key == title_key or (heading and title_key.startswith(key))):
                continue  # the page repeats the job title
            words = len(re.findall(r"[A-Za-z]{2,}", line))
            if not bullet and not line.endswith(":") and words < 4 and not (heading and words >= 2):
                continue  # stray labels: employer, city, job type
            if bullet:
                if current:
                    out.append(" ".join(current))
                    current = []
                out.append(line if re.match(r"\d+[.)]\s", line) else "• " + line)
            else:
                current.append(line)
        if current:
            out.append(" ".join(current))
    result = []
    for para in out:
        while len(para) > 700:  # break very long blocks at a sentence
            cut = para.rfind(". ", 0, 600)
            cut = cut + 1 if cut > 200 else 600
            result.append(para[:cut].strip())
            para = para[cut:].strip()
        result.append(para)
    trimmed = []
    for para in result:
        if total + len(para) > limit:
            trimmed.append(para[: max(limit - total, 0)].rsplit(" ", 1)[0] + " …")
            break
        trimmed.append(para)
        total += len(para)
    return trimmed


def clean_title(title, employer=""):
    """Drop site names that web pages add to titles ("— Google Careers", "Jobs at Amgen in ...")."""
    t = str(title or "").strip()
    t = re.sub(r"\s*[|–—]\s*[^|–—]*\b(?:Careers|Jobs|Job Board|Careers Site)\b[^|–—]*$", "", t)
    t = re.sub(r"\s+-\s+[\w-]+\.(?:com|io|co|org|net)$", "", t, flags=re.I)
    t = re.sub(r"\s+Jobs at\s+.+$", "", t)
    if employer and employer != "Not stated":
        name = re.escape(employer)
        t = re.sub(r"\s*[|–—]\s*" + name + r"\s*$", "", t, flags=re.I)
        t = re.sub(r"\s+@\s*" + name + r"\b.*$", "", t, flags=re.I)
    return t or str(title or "")


def location_hint(description):
    """A location the page states but our feed missed: Google's "*place*City" icon line or a "Location:" line."""
    text = ESCAPE.sub(r"\1", html.unescape(str(description or "")[:20000]))
    found = re.search(r"\*place\*\s*([^\n*]{2,80})", text) or re.search(r"(?im)^\s*(?:job )?location\s*[:\-]\s*\**\s*([^\n*]{2,80})$", text)
    return found[1].strip() if found else ""
