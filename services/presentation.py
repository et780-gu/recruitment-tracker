"""Presentation-only helpers. Never interpolate unescaped posting content into HTML."""
from base64 import b64encode
from html import escape
from pathlib import Path
import re
from services.employer_names import display_employer
import streamlit as st

CSS = """
<style>
:root {
    --app-font: -apple-system, BlinkMacSystemFont, "Segoe UI", system-ui, sans-serif;
    --navy: #041e42;
    --ink: #172438;
    --muted: #516075;
    --paper: #f5f6f8;
    --line: #d9dfe7;
}
.stApp, .stApp [data-testid="stMarkdownContainer"], .stApp button, .stApp input, .stApp textarea,
.stApp [data-baseweb="select"], .stApp [data-baseweb="tag"] {
    font-family: var(--app-font);
}
.stApp, [data-testid="stHeader"] { background: var(--paper); color: var(--ink); }
.block-container { max-width: 1280px; padding: 2.2rem 2.5rem 4rem; }
.stApp h1, .stApp h2, .stApp h3 {
    font-family: var(--app-font);
    color: var(--navy);
    letter-spacing: -.04em;
    line-height: 1.12;
}
.stApp h1 { font-size: clamp(2.3rem, 5vw, 4rem); font-weight: 700; }
.stApp h2 { font-size: clamp(1.7rem, 3vw, 2.4rem); font-weight: 650; }
.stApp h3 { font-size: 1.25rem; font-weight: 650; }

.st-key-internship-navigation {
    background: #fff;
    border: 1px solid var(--line);
    border-radius: 20px;
    padding: .85rem 1.25rem;
    margin-bottom: 1.25rem;
}
.brand { color: var(--navy); font-weight: 700; font-size: 1.2rem; letter-spacing: -.035em; }
.brand span { color: var(--muted); }
.st-key-internship-navigation [role="radiogroup"] { gap: .3rem; flex-wrap: wrap; }
.st-key-internship-navigation [role="radiogroup"] label { padding: .35rem .65rem; border-radius: 999px; }
.st-key-internship-navigation [role="radiogroup"] label:hover,
.st-key-internship-navigation label:has(input:checked) { background: #e8eef6; }
.st-key-internship-navigation label:has(input:focus-visible) {
    outline: 2px solid var(--navy);
    outline-offset: 2px;
}

.hero { background: #e9eef5; border-radius: 28px; padding: clamp(1.5rem, 5vw, 4rem); text-align: center; }
.hero h2 { margin: 0; padding: 0; }
.hero p, .st-key-home-intro > [data-testid="stElementContainer"] > [data-testid="stMarkdown"] p {
    color: var(--muted);
    font-size: clamp(1rem, 2vw, 1.25rem);
    line-height: 1.55;
    max-width: 36rem;
    margin: .25rem auto 0;
    text-align: center;
}
.st-key-home-intro {
    background: #e9eef5;
    border-radius: 28px;
    padding: clamp(2rem, 7vw, 5.25rem) 1.25rem;
    text-align: center;
    margin-bottom: 1rem;
}
.st-key-home-intro h1 { padding: 0; text-align: center; }
.st-key-home-intro > :has(> .stButton) { align-self: center; }
.st-key-home-intro .stButton { display: flex; justify-content: center; }
.st-key-home-intro .stButton button { margin-top: .4rem; padding: .65rem 1.2rem; }

[data-testid="stMetric"], [data-testid="stVerticalBlockBorderWrapper"],
.st-key-home-search, .st-key-home-tracker, [class*="st-key-listing-"] {
    background: #fff;
    border-color: var(--line);
    border-radius: 22px;
}
[data-testid="stMetric"] { padding: 1.3rem 1.5rem; }
[data-testid="stMetricValue"] {
    color: var(--navy);
    font-weight: 700;
    letter-spacing: -.045em;
}
[data-testid="stExpander"] details { background: #fff; border-color: var(--line); border-radius: 14px; }
.stButton button, .stLinkButton a, .stDownloadButton button {
    border-radius: 999px;
    min-height: 44px;
    font-weight: 600;
}
.stButton button:focus-visible, .stLinkButton a:focus-visible, .stDownloadButton button:focus-visible {
    outline: 2px solid var(--navy);
    outline-offset: 2px;
}
[data-testid="stTextInput"] input { min-height: 44px; }

.role-head { display: flex; align-items: flex-start; gap: 14px; margin: .15rem 0 .6rem; }
.employer-tile {
    position: relative;
    isolation: isolate;
    display: grid;
    place-items: center;
    flex: none;
    width: 48px;
    height: 48px;
    background: #fff;
    border: 1px solid var(--line);
    border-radius: 13px;
    color: var(--navy);
    font-weight: 700;
}
.employer-tile img { position: absolute; inset: 0; width: 100%; height: 100%; padding: 16%; object-fit: contain; background: #fff; border-radius: inherit; }
.role-title { font-size: 1.18rem; font-weight: 700; color: var(--navy); line-height: 1.3; letter-spacing: -.02em; overflow-wrap: anywhere; }
.role-company { font-size: .98rem; font-weight: 600; color: var(--ink); margin-top: .3rem; overflow-wrap: anywhere; }
.role-meta, .lead { font-size: .85rem; color: var(--muted); margin-top: .25rem; overflow-wrap: anywhere; }
.chips { display: flex; flex-wrap: wrap; gap: .4rem; margin: .5rem 0 .7rem; }
.chip { background: #e9eef5; color: var(--navy); border-radius: 999px; padding: .3rem .65rem; font-size: .78rem; font-weight: 600; }

.st-key-compact-pagination { width: fit-content; max-width: 100%; margin: 0 auto; }
.st-key-compact-pagination [data-testid="stHorizontalBlock"] { display: flex; flex-wrap: wrap; justify-content: center; gap: 6px; }
.st-key-compact-pagination [data-testid="stColumn"] { flex: 0 0 auto!important; width: auto!important; min-width: 0!important; }
.st-key-compact-pagination .stButton button { width: auto!important; min-width: 38px; min-height: 36px; padding: 4px 10px; white-space: nowrap; font-size: .85rem; }
.st-key-compact-pagination [data-testid="stCaptionContainer"] { text-align: center; }
@media (max-width: 700px) {
    .block-container { padding: 1.4rem 1rem 3rem; }
    .st-key-internship-navigation { padding: .75rem; }
}
</style>
"""

def apply_style():
    st.markdown(CSS,unsafe_allow_html=True)

def hero():
    st.markdown('<div class="hero"><h2>Find your next opportunity.</h2><p>Discover internships, explore career paths and keep every application organized in one place.</p></div>',unsafe_allow_html=True)

LOGOS = Path(__file__).resolve().parents[1] / "assets" / "logos"


def logo_tile(company):
    name = escape(company, quote=True)
    initial = escape(company[:1].upper() if company != "Not stated" else "?")
    slug = re.sub(r"[^a-z0-9]+", "-", company.lower()).strip("-")
    image = LOGOS / (slug + ".png")
    if slug and image.is_file():
        encoded = b64encode(image.read_bytes()).decode("ascii")
        return f'<span class="employer-tile" title="{name}"><img src="data:image/png;base64,{encoded}" alt="{name}"></span>'
    return f'<span class="employer-tile" role="img" aria-label="{name}" title="{name}">{initial}</span>'


def role_header(job, categories):
    company=display_employer(job)
    title=escape(str(job["title"]))
    location=escape(str(job.get("location") or "Not stated"))
    chips="".join('<span class="chip">'+escape(str(c))+'</span>' for c in categories)
    st.markdown(f'<div class="role-head">{logo_tile(company)}<div><div class="role-title">{title}</div><div class="role-company">{escape(company)}</div><div class="role-meta">Location: {location}</div></div></div><div class="chips">{chips}</div>',unsafe_allow_html=True)
    if job.get("verification"):
        st.markdown('<div class="lead">'+'Application status: Check original posting'+'</div>',unsafe_allow_html=True)
