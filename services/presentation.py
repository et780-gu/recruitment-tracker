"""Presentation-only helpers. Never interpolate unescaped posting content into HTML."""
from base64 import b64encode
from functools import lru_cache
from html import escape
from pathlib import Path
import re
from services.employer_names import display_employer
import streamlit as st

# v2 design tokens: ink, paper, one signal blue. Inter Tight headings, Inter body, JetBrains Mono labels.
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter+Tight:wght@500;600;700&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500&display=swap');
:root {
    --ink: #0b0d12; --paper: #f4f3ef; --stone: #e9e7e1; --white: #fff;
    --line: #d6d4cd; --tile: #e3e1db; --row: #f1efea;
    --muted: #5b5f6a; --body: #3a3e48; --secondary: #4a4e58;
    --signal: #2b4cff; --signal-strong: #1a34c8; --signal-tint: #dce3ff; --signal-wash: #f3f5ff; --signal-border: #c9d3ff;
    --on-dark: #8fa2ff; --on-dark-muted: #b7bbc6;
    --amber-tint: #fbebdd; --amber: #8a4a12; --green-tint: #ddf3e9; --green: #14694a;
    --display: 'Inter Tight', Inter, system-ui, sans-serif;
    --body-font: Inter, system-ui, -apple-system, sans-serif;
    --mono: 'JetBrains Mono', ui-monospace, monospace;
}
.stApp, .stApp [data-testid="stMarkdownContainer"], .stApp button, .stApp input, .stApp textarea,
.stApp [data-baseweb="select"], .stApp [data-baseweb="tag"], .stApp label { font-family: var(--body-font); }
.stApp, [data-testid="stHeader"] { background: var(--paper); color: var(--ink); }
[data-testid="stHeader"] { height: 0; }
[data-testid="stStatusWidget"] { display: none !important; }
[data-testid="stDecoration"] { display: none; }
.block-container { max-width: 1360px; padding: 3.2rem 2rem 4rem; }
.stApp h1, .stApp h2, .stApp h3, .stApp h4 { font-family: var(--display); color: var(--ink); letter-spacing: -.025em; line-height: 1.15; }
.stApp h1 { font-size: clamp(1.9rem, 3vw, 2.4rem); font-weight: 600; padding: .2rem 0 .4rem; }
.stApp h2 { font-size: 1.3rem; font-weight: 600; }
.stApp h3 { font-size: 1.05rem; font-weight: 600; }
.stApp p, .stApp li { color: var(--ink); }
[data-testid="stCaptionContainer"], .stApp small { color: var(--muted) !important; }
.kicker { font-family: var(--mono); font-size: .74rem; letter-spacing: .08em; color: var(--muted); text-transform: uppercase; }

/* App header: dark band with brand, navigation and the demo student */
.st-key-app-header { background: var(--ink); border-radius: 16px; padding: .55rem 1rem; margin-bottom: 1.4rem; }
.st-key-app-header [data-testid="stHorizontalBlock"] { align-items: center; }
.brand { display: flex; align-items: center; gap: 10px; color: #fff; font-family: var(--display); font-weight: 600; font-size: 1rem; white-space: nowrap; }
.brand-mark { width: 28px; height: 28px; border-radius: 7px; background: var(--signal); display: inline-flex; align-items: center; justify-content: center; }
.st-key-app-header [data-testid="stPageLink"] a { border-radius: 8px; padding: .3rem .7rem; }
.st-key-app-header [data-testid="stPageLink"] a p { color: var(--on-dark-muted) !important; font-size: .9rem; white-space: nowrap; }
.st-key-app-header [data-testid="stPageLink"] a:hover { background: rgba(255,255,255,.08); }
.st-key-app-header [data-testid="stPageLink"] a:hover p { color: #fff !important; }
.st-key-app-header [data-testid="stPageLink-NavLink"][aria-current="page"],
.st-key-app-header a[aria-current="page"] { background: rgba(255,255,255,.12); }
.st-key-app-header a[aria-current="page"] p { color: #fff !important; font-weight: 500; }
.st-key-app-header [data-baseweb="select"] > div { background: rgba(255,255,255,.08); border-color: rgba(255,255,255,.18); }
.st-key-app-header [data-baseweb="select"] * { color: #fff !important; }
.st-key-app-header label p { color: var(--on-dark-muted) !important; }
.demo-note { background: var(--amber-tint); color: var(--amber); border-radius: 10px; padding: .55rem .9rem; font-size: .85rem; margin: -0.6rem 0 1rem; }

/* Cards */
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"]) { border-radius: 18px; }
[data-testid="stVerticalBlockBorderWrapper"], [data-testid="stMetric"], [class*="st-key-card-"], [class*="st-key-listing-"] {
    background: var(--white); border-color: var(--tile) !important; border-radius: 16px;
}
[class*="st-key-dark-"] { background: var(--ink) !important; border-radius: 18px; padding: 1.2rem 1.3rem; }
[class*="st-key-dark-"] p, [class*="st-key-dark-"] h2, [class*="st-key-dark-"] h3, [class*="st-key-dark-"] strong { color: #fff !important; }
[class*="st-key-dark-"] [data-testid="stCaptionContainer"] p { color: var(--on-dark-muted) !important; }
[class*="st-key-dark-"] .stButton button[kind^="primary"] { background: var(--signal); border-color: var(--signal); }
[class*="st-key-dark-"] .stButton button[kind^="primary"]:hover { background: var(--signal-strong); border-color: var(--signal-strong); }
[class*="st-key-dark-"] .stButton button[kind^="primary"] p { color: #fff !important; }
[data-testid="stMetric"] { padding: 1rem 1.2rem; border: 1px solid var(--tile); }
[data-testid="stMetricLabel"] p { color: var(--secondary) !important; font-size: .85rem; }
[data-testid="stMetricValue"] { font-family: var(--display); color: var(--ink); font-weight: 600; letter-spacing: -.03em; }
[data-testid="stExpander"] details { background: var(--white); border-color: var(--tile); border-radius: 12px; }
[data-testid="stExpander"] summary p { font-weight: 500; }

/* Controls */
.stButton button, .stLinkButton a, .stDownloadButton button, .stFormSubmitButton button { border-radius: 10px; min-height: 44px; font-weight: 600; }
.stButton button[kind^="primary"], .stFormSubmitButton button[kind^="primary"], .stLinkButton a[kind^="primary"] { background: var(--ink); border-color: var(--ink); color: #fff; }
.stButton button[kind^="primary"] p, .stFormSubmitButton button[kind^="primary"] p, .stLinkButton a[kind^="primary"] p { color: #fff !important; }
.stButton button[kind^="primary"]:hover, .stFormSubmitButton button[kind^="primary"]:hover { background: #23262e; border-color: #23262e; color: #fff; }
.stButton button:disabled, .stFormSubmitButton button:disabled, .stDownloadButton button:disabled { opacity: .45; cursor: not-allowed; }
.stButton button:focus-visible, .stLinkButton a:focus-visible, .stDownloadButton button:focus-visible { outline: 3px solid var(--signal); outline-offset: 2px; }
[data-testid="stTextInput"] input, [data-testid="stNumberInput"] input { min-height: 44px; }
[data-testid="stSegmentedControl"] button, [data-testid="stPills"] button { min-height: 40px; }
[data-testid="stCode"] pre { background: #f7f8ff !important; border: 1px solid var(--signal-border); border-radius: 12px; }
[data-testid="stCode"] code { font-family: var(--body-font) !important; font-size: .9rem; color: var(--ink); white-space: pre-wrap; }

/* Badges and small parts */
.badges { display: flex; flex-wrap: wrap; gap: 6px; margin: .35rem 0 .4rem; }
.badge { display: inline-flex; align-items: center; font-size: .76rem; padding: .22rem .55rem; border-radius: 6px; background: var(--row); color: var(--secondary); white-space: nowrap; }
.badge.positive, .badge.strong-fit { background: var(--signal-tint); color: var(--signal-strong); font-weight: 500; }
.badge.good-fit { background: var(--row); color: var(--ink); font-weight: 500; }
.badge.stretch, .badge.amber { background: var(--amber-tint); color: var(--amber); font-weight: 500; }
.badge.green { background: var(--green-tint); color: var(--green); font-weight: 500; }
.badge.pending { background: transparent; border: 1px dashed #cfccc4; color: var(--muted); }
.reason { display: flex; gap: 8px; align-items: flex-start; font-size: .9rem; margin: .2rem 0; color: var(--ink); }
.reason i { font-style: normal; width: 18px; height: 18px; flex: none; border-radius: 99px; display: inline-flex; align-items: center; justify-content: center; font-size: .7rem; font-weight: 700; background: var(--signal-tint); color: var(--signal-strong); margin-top: 2px; }
.reason i.note { background: var(--amber-tint); color: var(--amber); }
.stepper { display: flex; gap: 8px; flex-wrap: wrap; margin: .3rem 0 1.2rem !important; padding: 0 !important; list-style: none; font-size: .85rem; }
.stepper li { margin: 0 !important; padding: .3rem .8rem; border-radius: 999px; color: var(--muted); background: var(--white); border: 1px solid var(--tile); }
.stepper li.done { color: var(--signal-strong); border-color: var(--signal-border); }
.stepper li.current { background: var(--ink); color: #fff; border-color: var(--ink); font-weight: 600; }
.task-day { font-family: var(--mono); font-size: .72rem; color: var(--muted); }
.big-num { font-family: var(--display); font-size: 3rem; font-weight: 600; letter-spacing: -.03em; line-height: 1.05; }
.person { display: flex; gap: 12px; align-items: center; }
.initials { width: 38px; height: 38px; flex: none; border-radius: 99px; background: #ecEAe4; display: inline-flex; align-items: center; justify-content: center; font-weight: 600; font-size: .8rem; color: var(--ink); }
.col-head { display: flex; justify-content: space-between; font-weight: 600; font-size: .92rem; padding: .2rem .1rem .5rem; }
[class*="st-key-card-col-"] .stButton button { justify-content: flex-start; text-align: left; min-height: 0; padding: .5rem .6rem; }
[class*="st-key-card-col-"] .stButton button p { font-size: .82rem; line-height: 1.35; font-weight: 500; white-space: pre-line; text-align: left; }
.col-head span { font-family: var(--mono); font-weight: 400; color: var(--secondary); font-size: .8rem; }

/* Role header (shared with Discover) */
.role-head { display: flex; align-items: flex-start; gap: 14px; margin: .15rem 0 .4rem; }
.employer-tile { position: relative; isolation: isolate; display: grid; place-items: center; flex: none; width: 44px; height: 44px;
    background: #fff; border: 1px solid var(--tile); border-radius: 10px; color: var(--ink); font-family: var(--display); font-weight: 700; font-size: 1.05rem; }
.employer-tile.lg { width: 56px; height: 56px; border-radius: 12px; font-size: 1.3rem; }
.employer-tile img { position: absolute; inset: 0; width: 100%; height: 100%; padding: 18%; object-fit: contain; background: #fff; border-radius: inherit; }
.role-title { font-size: 1.02rem; font-weight: 600; color: var(--ink); line-height: 1.35; overflow-wrap: anywhere; }
.role-company { font-size: .88rem; color: var(--secondary); margin-top: .15rem; overflow-wrap: anywhere; }
.role-meta, .lead { font-size: .82rem; color: var(--muted); margin-top: .15rem; overflow-wrap: anywhere; }
.chips { display: flex; flex-wrap: wrap; gap: .35rem; margin: .3rem 0 .5rem; }
.chip { background: var(--row); color: var(--ink); border-radius: 999px; padding: .25rem .6rem; font-size: .76rem; }

@media (max-width: 760px) {
    .block-container { padding: 3rem .9rem 3rem; }
    .st-key-app-header { padding: .6rem; }
    /* Keep navigation, checklist rows and progress tiles in rows on phones */
    .st-key-app-nav [data-testid="stHorizontalBlock"], [class*="st-key-row-"] [data-testid="stHorizontalBlock"] { flex-direction: row !important; flex-wrap: wrap; gap: .3rem !important; }
    .st-key-app-nav [data-testid="stColumn"] { width: auto !important; min-width: 0 !important; flex: 0 0 auto !important; }
    [class*="st-key-row-task-"] [data-testid="stHorizontalBlock"] { flex-wrap: nowrap; }
    [class*="st-key-row-task-"] [data-testid="stColumn"] { min-width: 0 !important; }
    [class*="st-key-row-task-"] [data-testid="stColumn"]:first-child { flex: 0 0 28px !important; }
    [class*="st-key-row-task-"] [data-testid="stColumn"]:nth-child(2) { flex: 1 1 auto !important; }
    [class*="st-key-row-task-"] [data-testid="stColumn"]:nth-child(3) { flex: 0 0 72px !important; }
    .st-key-row-metrics [data-testid="stColumn"] { flex: 1 1 30% !important; min-width: 0 !important; }
    .st-key-row-metrics [data-testid="stMetric"] { padding: .65rem .7rem; }
    .st-key-row-metrics [data-testid="stMetricLabel"], .st-key-row-metrics [data-testid="stMetricLabel"] * { white-space: normal !important; overflow: visible !important; text-overflow: clip !important; font-size: .72rem !important; line-height: 1.2; }
    .st-key-row-metrics [data-testid="stMetricValue"], .st-key-row-metrics [data-testid="stMetricValue"] * { font-size: 1.15rem !important; overflow: visible !important; text-overflow: clip !important; }
    .big-num { font-size: 2.3rem; }
}
@media (prefers-reduced-motion: reduce) { * { transition: none !important; animation: none !important; } }
</style>
"""


def apply_style():
    st.markdown(CSS, unsafe_allow_html=True)


def hero():
    """Kept for compatibility with older pages."""
    st.markdown('<div class="kicker">Summer 2027 · MBA and master\'s recruiting</div>', unsafe_allow_html=True)


LOGOS = Path(__file__).resolve().parents[1] / "assets" / "logos"


@lru_cache(maxsize=256)
def _logo_data(slug):
    image = LOGOS / (slug + ".png")
    return b64encode(image.read_bytes()).decode("ascii") if slug and image.is_file() else None


def logo_tile(company, large=False):
    """One logo standard everywhere: white tile, contained logo, first-letter fallback."""
    name = escape(company, quote=True)
    initial = escape(company[:1].upper() if company != "Not stated" else "?")
    slug = re.sub(r"[^a-z0-9]+", "-", company.lower()).strip("-")
    size = " lg" if large else ""
    encoded = _logo_data(slug)
    if encoded:
        return f'<span class="employer-tile{size}" title="{name}"><img src="data:image/png;base64,{encoded}" alt="{name}"></span>'
    return f'<span class="employer-tile{size}" role="img" aria-label="{name}" title="{name}">{initial}</span>'


def role_header(job, categories):
    company=display_employer(job)
    title=escape(str(job["title"]))
    location=escape(str(job.get("location") or "Not stated"))
    chips="".join('<span class="chip">'+escape(str(c))+'</span>' for c in categories)
    shown_company = "Employer not listed" if company == "Not stated" else company
    st.markdown(f'<div class="role-head">{logo_tile(company)}<div><div class="role-title">{title}</div><div class="role-company">{escape(shown_company)}</div><div class="role-meta">Location: {location}</div></div></div>' + (f'<div class="chips">{chips}</div>' if chips else ''),unsafe_allow_html=True)
    if job.get("verification"):
        st.markdown('<div class="lead">'+'Application status: Check original posting'+'</div>',unsafe_allow_html=True)


FIT_CLASS = {"Strong fit": "strong-fit", "Good fit": "good-fit", "Possible fit": "good-fit", "Stretch": "stretch"}


def badges(*items):
    """items: (text, tone) pairs. Text is escaped."""
    html = "".join(f'<span class="badge {tone}">{escape(str(text))}</span>' for text, tone in items if text)
    st.markdown(f'<div class="badges">{html}</div>', unsafe_allow_html=True)


def reasons(rows):
    html = "".join(f'<div class="reason"><i class="{"" if ok else "note"}" aria-hidden="true">{"✓" if ok else "!"}</i><span>{escape(text)}</span></div>' for ok, text in rows)
    if html:
        st.markdown(html, unsafe_allow_html=True)


def kicker(text):
    st.markdown(f'<div class="kicker">{escape(text)}</div>', unsafe_allow_html=True)


def initials(name):
    return "".join(part[0] for part in name.split()[:2]).upper()


def person_line(name, subtitle):
    st.markdown(f'<div class="person"><span class="initials">{escape(initials(name))}</span><span><b>{escape(name)}</b><br><small>{escape(subtitle)}</small></span></div>', unsafe_allow_html=True)


BRAND = ('<div class="brand"><span class="brand-mark"><svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="#fff" '
         'stroke-width="1.8" aria-hidden="true"><path d="M2 4h12M2 8h8M2 12h5"/></svg></span>Internship Assistant</div>')
