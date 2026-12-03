"""Presentation-only helpers. Never interpolate unescaped posting content into HTML."""
from base64 import b64encode
from html import escape
from pathlib import Path
import re
from services.employer_names import display_employer
import streamlit as st

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Inter+Tight:wght@600;700&family=JetBrains+Mono:wght@400;500&display=swap');
:root {--ink:#0b0d12;--paper:#f4f3ef;--line:#d6d4cd;--tile-border:#e3e1db;--muted:#5b5f6a;--signal:#2b4cff}
.stApp {font-family:Inter,sans-serif}
h1,h2,h3,.brand,.role-title {font-family:'Inter Tight',Inter,sans-serif}
.eyebrow {font-family:'JetBrains Mono',monospace}
.st-key-internship-navigation {background:var(--ink);padding:14px 20px;border-radius:14px;margin-bottom:18px}
.st-key-internship-navigation .brand,.st-key-internship-navigation label p {color:white}
.st-key-internship-navigation .brand span {color:#aebcff}
.role-head .employer-tile {position:relative;isolation:isolate;display:grid;place-items:center;flex:none;width:44px;height:44px;background:white;border:1px solid var(--tile-border);border-radius:10px;color:var(--ink);font-weight:700}
.employer-tile img {position:absolute;inset:0;width:100%;height:100%;padding:18%;object-fit:contain;background:white;border-radius:inherit}
@media(max-width:760px){.st-key-internship-navigation [role=radiogroup]{flex-wrap:wrap}}

.stApp {background:#f4f3ef;color:#0b0d12}
[data-testid="stHeader"] {background:#f4f3ef}
[data-testid="stSidebar"] {background:#fff;border-right:1px solid #e3e8ef}
.block-container {max-width:1480px;padding:2.2rem 3rem 4rem}
h1,h2,h3 {letter-spacing:-.035em;line-height:1.2}
h1 {font-size:2.15rem!important;font-weight:750!important}
h2 {font-size:1.65rem!important;font-weight:700!important}
h3 {font-size:1.13rem!important;font-weight:650!important}
[data-testid="stMetric"] {background:#fff;border:1px solid #e2e8f0!important;border-radius:18px;padding:1.2rem 1.4rem;box-shadow:0 3px 12px #142b4710}
[data-testid="stMetricValue"] {font-weight:750;letter-spacing:-.045em;color:#0b0d12}
[data-testid="stVerticalBlockBorderWrapper"] {background:#fff;border-color:#e3e1db!important;border-radius:16px!important}
[data-testid="stExpander"] details {background:#fff;border:1px solid #e3e1db;border-radius:12px}
.stButton button,.stLinkButton a,.stDownloadButton button {border-radius:10px;min-height:42px;font-weight:600}
.stButton button[kind="primary"] {background:#2b4cff;border-color:#2b4cff;color:white}
[data-testid="stTextInput"] input {min-height:43px}
[data-testid="stRadio"] [role="radiogroup"] {gap:.55rem}
[data-testid="stRadio"] label {padding:.3rem .4rem}
[data-testid="stSidebar"] [data-testid="stRadio"] label {padding:.65rem .6rem;border-radius:9px}
[data-testid="stSidebar"] [data-testid="stRadio"] label:hover {background:#e9f4f2}
.brand {font-weight:800;font-size:1.3rem;letter-spacing:-.055em;color:#112d4e;margin:.2rem 0 .3rem}
.brand span {color:#2b4cff}
.eyebrow {font-size:.69rem;text-transform:uppercase;letter-spacing:.14em;font-weight:750;color:#2b4cff;margin-bottom:.5rem}
.hero {background:linear-gradient(115deg,#0b0d12,#252b46);color:#fff;border-radius:22px;padding:2rem 2.3rem;margin:.3rem 0 1rem;box-shadow:0 12px 26px #0b0d1218}
.hero .eyebrow {color:#aebcff}
.hero h2 {color:#fff!important;font-size:2rem!important;margin:.25rem 0 .65rem;padding:0}
.hero p {color:#dce9f2;font-size:1rem;margin:0;max-width:690px;line-height:1.6}
.role-head {display:flex;align-items:flex-start;gap:14px;margin:2px 0 10px}
.role-icon {background:#e5f3f0;color:#2b4cff;width:44px;height:44px;flex:0 0 44px;border-radius:12px;display:flex;align-items:center;justify-content:center;font-weight:800;font-size:1.1rem}
.role-title {font-size:1.08rem;font-weight:700;color:#0b0d12;line-height:1.4;overflow-wrap:anywhere}
.role-company {font-size:1rem;font-weight:700;color:#2b4cff;margin-top:5px;overflow-wrap:anywhere}
.role-meta {font-size:.82rem;color:#5b5f6a;margin-top:4px;overflow-wrap:anywhere}
.chips {display:flex;flex-wrap:wrap;gap:6px;margin:8px 0 10px}
.chip {background:#f1efea;color:#3a3e48;border-radius:7px;padding:4px 8px;font-size:.72rem;font-weight:600}
.lead {font-size:.75rem;color:#5b5f6a;margin:4px 0 8px;overflow-wrap:anywhere}
.st-key-compact-pagination {width:fit-content;max-width:100%;margin:0 auto}
.st-key-compact-pagination [data-testid="stHorizontalBlock"] {display:flex;flex-wrap:wrap;justify-content:center;gap:6px}
.st-key-compact-pagination [data-testid="stColumn"] {flex:0 0 auto!important;width:auto!important;min-width:0!important}
.st-key-compact-pagination .stButton button {width:auto!important;min-width:38px;min-height:36px;padding:4px 10px;white-space:nowrap;font-size:.85rem}
.st-key-compact-pagination [data-testid="stCaptionContainer"] {text-align:center}
@media(max-width:700px){.block-container{padding:1.4rem 1rem 3rem}.hero{padding:1.3rem}.hero h2{font-size:1.55rem!important}}
</style>
"""

def apply_style():
    st.markdown(CSS,unsafe_allow_html=True)

def hero():
    st.markdown('<div class="hero"><div class="eyebrow">MBA CAREER WORKSPACE</div><h2>Find your next opportunity.</h2><p>Discover internships, explore career paths and keep every application organized in one place.</p></div>',unsafe_allow_html=True)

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
