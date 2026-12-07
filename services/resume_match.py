"""Extract sample resume text and measure explicit skill overlap."""
from io import BytesIO
from pathlib import PurePath
import re
from xml.etree import ElementTree
from zipfile import ZipFile

from services.mba_search import FAMILIES

MAX_FILE_BYTES = 2 * 1024 * 1024
MAX_DOCX_XML_BYTES = 4 * 1024 * 1024
MAX_PDF_PAGES = 10
WORD_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
SKILLS = sorted({term for _, skills in FAMILIES.values() for term in skills.split("|")}
                | {"excel", "sql", "python", "tableau", "power bi", "data visualization",
                   "financial reporting", "customer interviews", "project planning"})
SKILL_PATTERNS = {
    term: re.compile(r"(?<!\w)" + re.escape(term).replace(r"\ ", r"\s+") + r"(?!\w)", re.I)
    for term in SKILLS
}
SEPARATORS = str.maketrans({"–": "-", "—": "-", "‑": "-"})


def extract_text(filename, data):
    if len(data) > MAX_FILE_BYTES:
        raise ValueError("Use a file of 2 MB or less.")
    suffix = PurePath(filename).suffix.lower()
    if suffix == ".txt":
        text = data.decode("utf-8-sig")
    elif suffix == ".docx":
        with ZipFile(BytesIO(data)) as archive:
            document = archive.getinfo("word/document.xml")
            if document.file_size > MAX_DOCX_XML_BYTES:
                raise ValueError("The document is too large to read.")
            root = ElementTree.fromstring(archive.read(document))
        text = "\n".join("".join(node.text or "" for node in paragraph.iter(WORD_NS + "t"))
                         for paragraph in root.iter(WORD_NS + "p"))
    elif suffix == ".pdf":
        from pypdf import PdfReader

        reader = PdfReader(BytesIO(data))
        if reader.is_encrypted or len(reader.pages) > MAX_PDF_PAGES:
            raise ValueError("Use an unlocked PDF of 10 pages or fewer.")
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
    else:
        raise ValueError("Use a PDF, DOCX, or TXT file.")
    if not text.strip():
        raise ValueError("No selectable text found. Use a text-based PDF, DOCX, or TXT file.")
    return text.strip()


def skills_in(text):
    normalized = text.translate(SEPARATORS)
    return frozenset(term for term, pattern in SKILL_PATTERNS.items() if pattern.search(normalized))


def compare_skills(resume_skills, description):
    """Return detected posting skills and their intersection with the resume."""
    posting_skills = skills_in(description)
    return posting_skills, resume_skills & posting_skills
