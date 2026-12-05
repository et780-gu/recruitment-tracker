"""Landing page: the public front door. Figures come from the published inventory, never hard-coded."""
from collections import Counter
from datetime import datetime
from html import escape
from zoneinfo import ZoneInfo

import streamlit as st

from services.employer_names import display_employer
from services.presentation import _logo_data, logo_tile
from views.context import ctx

import re

CSS = """
<style>
[data-testid="stHeader"], [data-testid="stToolbar"] { display: none !important; }
.block-container { max-width: none !important; padding: 0 !important; }
[data-testid="stMain"], .stMain { scroll-behavior: smooth; }
.block-container [data-testid="stVerticalBlock"]:has(> div .st-key-lp), .st-key-lp { gap: 0 !important; }
[data-testid="stElementContainer"]:has(style):not(:has(.lp)) { display: none; }
.st-key-lp [data-testid="stMarkdownContainer"] { margin: 0 !important; }
.st-key-lp [data-testid="stMarkdownContainer"] p { margin: 0; }
.lp-wrap { max-width: 1280px; margin: 0 auto; padding: 0 32px; box-sizing: border-box; }
.lp-mono { font-family: var(--mono); font-size: 12px; letter-spacing: .12em; text-transform: uppercase; }
.lp h1, .lp h2, .lp h3 { padding: 0 !important; margin: 0; font-family: var(--display); color: inherit; }
.lp a, .lp-ghost, .lp-anchors a { text-decoration: none !important; }
.lp h1 a, .lp h2 a, .lp h3 a, .lp [data-testid="stHeaderActionElements"] { display: none !important; }

/* Sticky navigation */
[data-testid="stLayoutWrapper"]:has(> .st-key-lp-nav), .st-key-lp-nav { position: sticky; top: 0; z-index: 50; }
.st-key-lp-nav { background: rgba(11,13,18,.88); backdrop-filter: blur(14px); border-bottom: 1px solid rgba(255,255,255,.08);
  padding: 0 max(32px, calc((100% - 1216px) / 2)); min-height: 68px; justify-content: center; }
.st-key-lp-nav-row { align-items: center; justify-content: space-between; gap: 24px !important; }
.st-key-lp-links { align-items: center; gap: 28px !important; justify-content: flex-end; }
.lp-brand { display: flex; align-items: center; gap: 12px; color: #fff; font-family: var(--display); font-weight: 600; font-size: 17px; letter-spacing: -.01em; white-space: nowrap; }
.lp-brand-mark { width: 30px; height: 30px; border-radius: 8px; background: var(--signal); display: inline-flex; align-items: center; justify-content: center; }
.lp-anchors { display: flex; gap: 28px; font-size: 14px; flex-wrap: wrap; }
.lp-anchors a { color: #C9CCD4 !important; }
.lp-anchors a:hover { color: #fff !important; }
.st-key-lp [data-testid="stPageLink"] a { border-radius: 999px; padding: 10px 18px; transition: background .15s; }
.st-key-lp [data-testid="stPageLink"] a p { font-weight: 600; font-size: 14px; white-space: nowrap; }
.st-key-lp-signin a p, .st-key-lp-today a p { color: #C9CCD4 !important; font-weight: 500 !important; }
.st-key-lp-signin a:hover, .st-key-lp-today a:hover { background: rgba(255,255,255,.08) !important; }
.st-key-lp-today-hero a { border: 1px solid rgba(255,255,255,.24); padding: 15px 26px !important; }
.st-key-lp-today-hero a p { color: #fff !important; font-weight: 500 !important; font-size: 15px !important; }
.st-key-lp-today-hero a:hover { border-color: #fff; }
.st-key-lp-start-nav a { background: #fff !important; }
.st-key-lp-start-nav a p { color: var(--ink) !important; }

/* Hero */
.st-key-lp-hero { background: var(--ink); color: #fff; position: relative; overflow: hidden; gap: 0 !important;
  background-image: linear-gradient(rgba(255,255,255,.045) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,.045) 1px, transparent 1px);
  background-size: 64px 64px; padding: 120px max(32px, calc((100% - 1216px) / 2)) 72px; }
.lp-hero-copy { max-width: 980px; animation: lp-up .9s cubic-bezier(.2,.7,.2,1) both; }
.lp-hero-copy .lp-mono { font-size: 13px; color: var(--on-dark); margin-bottom: 28px; }
.lp-hero-copy h1 { font-weight: 600; font-size: clamp(48px, 7.2vw, 104px) !important; line-height: .98 !important; letter-spacing: -.035em; }
.lp-hero-copy .lp-lead { margin: 32px 0 0 !important; max-width: 660px; font-size: 20px !important; line-height: 1.55; color: var(--on-dark-muted); }
.st-key-lp-hero-ctas { margin: 40px 0 64px; gap: 14px !important; align-items: center; }
.st-key-lp-start-hero a { background: var(--signal) !important; padding: 16px 26px !important; }
.st-key-lp-start-hero a p { color: #fff !important; font-size: 15px !important; }
.st-key-lp-start-hero a:hover { background: var(--signal-strong) !important; }
.lp-ghost { display: inline-block; color: #fff !important; padding: 15px 26px; border-radius: 999px; font-weight: 500; font-size: 15px; border: 1px solid rgba(255,255,255,.24); }
.lp-ghost:hover { border-color: #fff; }
.lp-stats { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 1px; background: rgba(255,255,255,.1); border: 1px solid rgba(255,255,255,.1); border-radius: 14px; overflow: hidden; }
.lp-stats > div { background: var(--ink); padding: 22px 24px; }
.lp-stats .lp-mono { font-size: 11px; letter-spacing: .1em; color: #8B90A0; }
.lp-stats b { display: block; font-family: var(--display); font-size: 28px; font-weight: 500; margin-top: 8px; }
.lp-stats small { display: block; color: #8B90A0; font-size: 12px; margin-top: 4px; }

/* Employer marquee */
.lp-employers { background: var(--ink); color: #fff; padding: 8px 0 96px; overflow: hidden; }
.lp-employers .lp-mono { color: #8B90A0; margin-bottom: 28px; }
.lp-track { overflow: hidden; -webkit-mask-image: linear-gradient(90deg, transparent, #000 8%, #000 92%, transparent); mask-image: linear-gradient(90deg, transparent, #000 8%, #000 92%, transparent); }
.lp-track + .lp-track { margin-top: 16px; }
.lp-mq, .lp-mqr { display: flex; gap: 16px; width: max-content; padding: 8px 0; }
.lp-mq { animation: lp-mq 60s linear infinite; }
.lp-mqr { animation: lp-mqr 70s linear infinite; }
.lp-mq:hover, .lp-mqr:hover { animation-play-state: paused; }
.lp-emp { display: flex; align-items: center; gap: 14px; padding: 14px 22px 14px 14px; border: 1px solid rgba(255,255,255,.12); border-radius: 14px; background: rgba(255,255,255,.03); flex-shrink: 0; }
.lp-emp .employer-tile { width: 44px; height: 44px; border-radius: 10px; background: #fff; border: 0; }
.lp-emp .employer-tile img { width: 28px; height: 28px; }
.lp-emp span.lp-emp-text { display: flex; flex-direction: column; gap: 2px; }
.lp-emp b { font-weight: 600; font-size: 15px; }
.lp-emp small { font-family: var(--mono); font-size: 11px; color: #8B90A0; }

/* Problem */
.lp-problem { padding: 160px 0 120px; }
.lp-problem .lp-mono { color: var(--muted); margin-bottom: 36px; }
.lp-statement { font-family: var(--display); font-weight: 500; font-size: clamp(34px, 4.6vw, 64px); line-height: 1.08; letter-spacing: -.03em; max-width: 1150px; }
.lp-statement span { display: block; animation: lp-rv linear both; animation-timeline: view(); animation-range: entry 30% cover 50%; }
.lp-statement span.blue { color: var(--signal); }
.lp-figures { margin-top: 120px; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 48px; align-items: end; border-top: 1px solid var(--line); padding-top: 48px; }
.lp-figures .lp-mono { letter-spacing: .1em; margin: 0; }
.lp-nums { display: flex; align-items: baseline; gap: 28px; margin-top: 20px; flex-wrap: wrap; }
.lp-num { font-family: var(--display); font-size: 120px; line-height: .9; font-weight: 500; letter-spacing: -.04em; }
.lp-num + div { font-size: 14px; color: var(--muted); margin-top: 10px; }
.lp-figures p { font-size: 18px !important; line-height: 1.6; color: var(--body); max-width: 520px; }
.lp-figures p a { color: var(--signal) !important; }

/* How it works: cards stack as you scroll */
.lp-method { background: var(--stone); padding: 120px 0 160px; }
.lp-method-head { display: flex; justify-content: space-between; align-items: end; gap: 32px; flex-wrap: wrap; margin-bottom: 64px; }
.lp-method-head h2 { font-weight: 600; font-size: clamp(36px, 4.4vw, 60px) !important; letter-spacing: -.03em; line-height: 1 !important; }
.lp-method-head p { max-width: 420px; color: var(--body); font-size: 16px !important; line-height: 1.6; }
.lp-step { position: sticky; margin-bottom: 48px; border-radius: 24px; min-height: 520px; padding: clamp(24px, 4vw, 48px); box-sizing: border-box; display: flex; flex-wrap: wrap; gap: clamp(28px, 4vw, 48px); box-shadow: 0 -12px 40px rgba(11,13,18,.12); }
.lp-step.dark { background: var(--ink); color: #fff; border: 1px solid rgba(255,255,255,.12); --sub: #B7BBC6; --label: #8FA2FF; --line2: rgba(255,255,255,.12); --panel: rgba(255,255,255,.04); --rowbg: rgba(255,255,255,.05); }
.lp-step.light { background: #fff; color: var(--ink); border: 1px solid #DAD8D2; --sub: #4A4E58; --label: var(--signal); --line2: #DAD8D2; --panel: var(--paper); --rowbg: #fff; }
.lp-step-copy { flex: 1 1 320px; min-width: 0; display: flex; flex-direction: column; justify-content: space-between; gap: 32px; }
.lp-step-copy .lp-mono { font-size: 13px; color: var(--label); }
.lp-step h3 { margin-top: 20px !important; font-weight: 600; font-size: clamp(32px, 3.4vw, 44px) !important; line-height: 1.04 !important; letter-spacing: -.03em; }
.lp-step-copy p { margin-top: 20px !important; font-size: 17px !important; line-height: 1.6; color: var(--sub); max-width: 460px; }
.lp-tags { display: flex; gap: 8px; flex-wrap: wrap; }
.lp-tags span { font-family: var(--mono); font-size: 12px; padding: 7px 12px; border-radius: 999px; border: 1px solid var(--line2); color: var(--sub); }
.lp-panel { flex: 1 1 320px; min-width: 0; background: var(--panel); border: 1px solid var(--line2); border-radius: 16px; padding: 24px; display: flex; flex-direction: column; gap: 10px; }
.lp-row { display: flex; justify-content: space-between; align-items: center; gap: 16px; padding: 14px 16px; border-radius: 10px; background: var(--rowbg); font-size: 14px; }
.lp-row > span:first-child { display: flex; flex-direction: column; gap: 4px; min-width: 0; }
.lp-row b { font-weight: 600; }
.lp-row small { color: var(--sub); font-size: 13px; }
.lp-pill { font-family: var(--mono); font-size: 12px; padding: 6px 10px; border-radius: 6px; white-space: nowrap; }
.dark .lp-pill.ok { background: rgba(143,162,255,.16); color: #B9C6FF; }
.dark .lp-pill.ns { background: rgba(255,255,255,.08); color: #C9CCD4; }
.light .lp-pill.ok { background: var(--signal-tint); color: var(--signal-strong); }
.light .lp-pill.ns { background: #ECEAE4; color: #4A4E58; }

/* Word band */
.lp-band { background: var(--ink); color: #fff; padding: 72px 0; overflow: hidden; }
.lp-band > div { display: flex; width: max-content; gap: 56px; animation: lp-mq 30s linear infinite; font-family: var(--display); font-weight: 600; font-size: clamp(64px, 9vw, 136px); letter-spacing: -.04em; white-space: nowrap; align-items: center; }
.lp-band span { display: flex; align-items: center; gap: 56px; }

/* Trust */
.lp-trust { padding: 140px 0; }
.lp-trust .lp-mono { color: var(--muted); margin-bottom: 24px; }
.lp-trust h2 { margin-bottom: 64px !important; font-weight: 600; font-size: clamp(36px, 4.4vw, 60px) !important; letter-spacing: -.03em; line-height: 1.02 !important; max-width: 820px; }
.lp-cols { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 1px; background: var(--line); border: 1px solid var(--line); border-radius: 18px; overflow: hidden; }
.lp-cols > div { background: var(--paper); padding: 36px; }
.lp-cols .n { font-family: var(--mono); font-size: 13px; color: var(--signal); }
.lp-cols h3 { margin: 20px 0 12px !important; font-size: 24px !important; font-weight: 600; letter-spacing: -.01em; }
.lp-cols p { color: var(--body); line-height: 1.6; font-size: 15px !important; }

/* Closing call to action */
.st-key-lp-cta { background: var(--signal); color: #fff; border-radius: 28px; padding: 96px 64px; margin: 0 auto 32px; width: calc(100% - 64px) !important; max-width: 1376px; box-sizing: border-box;
  flex-direction: row !important; flex-wrap: wrap; justify-content: space-between; align-items: flex-end; gap: 40px !important; }
.st-key-lp-cta > div { width: auto !important; flex: 0 1 auto; }
.st-key-lp-cta h2 { font-weight: 600; font-size: clamp(40px, 5.4vw, 80px) !important; letter-spacing: -.035em; line-height: .98 !important; max-width: 760px; }
.st-key-lp-start-cta a { background: #fff !important; padding: 18px 30px !important; }
.st-key-lp-start-cta a p { color: var(--ink) !important; font-size: 16px !important; }
.lp-footer { max-width: 1280px; margin: 0 auto; box-sizing: border-box; padding: 40px 32px 56px; display: flex; justify-content: space-between; gap: 24px; flex-wrap: wrap; font-size: 13px; color: var(--muted); }

@keyframes lp-mq { from { transform: translateX(0); } to { transform: translateX(-50%); } }
@keyframes lp-mqr { from { transform: translateX(-50%); } to { transform: translateX(0); } }
@keyframes lp-rv { from { opacity: .16; } to { opacity: 1; } }
@keyframes lp-up { from { opacity: 0; transform: translateY(24px); } to { opacity: 1; transform: none; } }
@media (prefers-reduced-motion: reduce) {
  .lp-mq, .lp-mqr, .lp-band > div, .lp-hero-copy { animation: none; }
  .lp-statement span { animation: none; opacity: 1; }
}
@media (max-width: 860px) {
  .lp-anchors { display: none; }
  .st-key-lp-nav-row { flex-wrap: nowrap !important; }
  .st-key-lp-nav { padding: 0 16px; }
  .st-key-lp-links [data-testid="stElementContainer"]:has(.lp-anchors) { display: none !important; }
  .st-key-lp-links { gap: 8px !important; }
  .lp-brand { font-size: 15px; }
}
@media (max-width: 480px) { .st-key-lp-signin, .st-key-lp-today { display: none !important; } }
@media (max-width: 860px) {
  .st-key-lp-hero { padding-top: 72px; }
  .lp-stats { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .lp-figures, .lp-cols { grid-template-columns: 1fr; }
  .lp-num { font-size: 88px; }
  .lp-problem { padding: 96px 0 80px; }
  .lp-step { min-height: 0; }
  .st-key-lp-cta { padding: 56px 28px; width: calc(100% - 32px) !important; }
}
</style>
"""

MARK = ('<svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="#fff" stroke-width="1.8" aria-hidden="true">'
        '<path d="M2 4h12M2 8h8M2 12h5"/></svg>')
STAR = ('<svg width="56" height="56" viewBox="0 0 56 56" fill="none" stroke="#2B4CFF" stroke-width="3" aria-hidden="true">'
        '<path d="M28 4v48M4 28h48M11 11l34 34M45 11L11 45"/></svg>')


def has_logo(company):
    return bool(_logo_data(re.sub(r"[^a-z0-9]+", "-", company.lower()).strip("-")))


def refreshed(published_at):
    try:
        when = datetime.fromisoformat(str(published_at)).astimezone(ZoneInfo("America/New_York"))
    except (TypeError, ValueError):
        return "Not stated", ""
    return f"{when:%b} {when.day}", f"{when.hour % 12 or 12}:{when:%M} {'AM' if when.hour < 12 else 'PM'} ET"


def employer_tile(company, count):
    noun = "listing" if count == 1 else "listings"
    return (f'<div class="lp-emp">{logo_tile(company)}<span class="lp-emp-text"><b>{escape(company)}</b>'
            f'<small>{count} open {noun}</small></span></div>')


def row(title, detail, pill, tone="ok"):
    return (f'<div class="lp-row"><span><b>{escape(title)}</b><small>{escape(detail)}</small></span>'
            f'<span class="lp-pill {tone}">{escape(pill)}</span></div>')


def step(top, tone, num, kicker, title, body, tags, rows):
    tags_html = "".join(f"<span>{escape(t)}</span>" for t in tags)
    return (f'<article class="lp-step {tone}" style="top:{top}px"><div class="lp-step-copy"><div>'
            f'<div class="lp-mono">{num} · {kicker}</div><h3>{escape(title)}</h3><p>{escape(body)}</p></div>'
            f'<div class="lp-tags">{tags_html}</div></div><div class="lp-panel">{"".join(rows)}</div></article>')


def render():
    c = ctx()
    pages = st.session_state["pages"]
    token = st.session_state.get("token")
    qp = {"s": token} if token else None
    start_page, start_label = (("dashboard", "Open my dashboard") if c.uid and (c.profile or {}).get("onboarded")
                               else ("upload", "Continue setup") if c.uid else ("register", "Get started"))
    counts = Counter(display_employer(job) for job in c.jobs)
    unnamed = counts.pop("Not stated", 0)
    named = [name for name, _ in counts.most_common()]
    logos = [name for name in named if has_logo(name)] or named
    day, clock = refreshed(c.published_at)
    st.markdown(CSS, unsafe_allow_html=True)

    with st.container(key="lp"):
        # Navigation
        with st.container(key="lp-nav"):
            with st.container(key="lp-nav-row", horizontal=True, vertical_alignment="center"):
                st.markdown(f'<div class="lp-brand"><span class="lp-brand-mark">{MARK}</span>Internship Assistant</div>',
                            unsafe_allow_html=True, width="content")
                with st.container(key="lp-links", horizontal=True, width="content", vertical_alignment="center"):
                    st.markdown('<nav class="lp-anchors lp" aria-label="On this page"><a href="#method">How it works</a>'
                                '<a href="#employers">Employers</a><a href="#trust">Data and trust</a></nav>',
                                unsafe_allow_html=True, width="content")
                    with st.container(key="lp-today", width="content"):
                        st.page_link(pages["today"], label="Today's list", query_params=qp)
                    if not c.uid:
                        with st.container(key="lp-signin", width="content"):
                            st.page_link(pages["signin"], label="Sign in")
                    with st.container(key="lp-start-nav", width="content"):
                        st.page_link(pages[start_page], label=start_label, query_params=qp)

        # Hero
        with st.container(key="lp-hero"):
            st.markdown(
                '<div class="lp lp-hero-copy" id="top"><div class="lp-mono">Summer 2027 · MBA and master’s internships</div>'
                '<h1>One list of the right internships, every morning.</h1>'
                '<p class="lp-lead">We check selected employers’ career sites every day, read each posting for sponsorship, '
                'experience and deadlines, then plan your week: which roles to apply to, which résumé to send and whom to ask.</p></div>',
                unsafe_allow_html=True)
            with st.container(key="lp-hero-ctas", horizontal=True, vertical_alignment="center"):
                with st.container(key="lp-start-hero", width="content"):
                    st.page_link(pages[start_page], label=start_label, query_params=qp)
                with st.container(key="lp-today-hero", width="content"):
                    st.page_link(pages["today"], label="Open today's list", query_params=qp)
            st.markdown(
                '<div class="lp-stats">'
                f'<div><div class="lp-mono">Last refresh</div><b>{escape(day)}</b><small>{escape(clock)}</small></div>'
                f'<div><div class="lp-mono">Employers tracked</div><b>{len(named)}</b><small>with a named employer</small></div>'
                '<div><div class="lp-mono">Fields read per posting</div><b>4</b><small>role, sponsorship, experience, deadline</small></div>'
                f'<div><div class="lp-mono">Open listings</div><b>{len(c.jobs)}</b><small>public postings, Summer 2027</small></div>'
                '</div>', unsafe_allow_html=True)

        # Employer marquee with real logos
        row_a = "".join(employer_tile(name, counts[name]) for name in logos)
        shift = len(logos) // 2
        row_b = "".join(employer_tile(name, counts[name]) for name in logos[shift:] + logos[:shift])
        st.markdown(
            '<section class="lp lp-employers" id="employers"><div class="lp-wrap lp-mono">Career sites we check each morning</div>'
            f'<div class="lp-track"><div class="lp-mq">{row_a}{row_a}</div></div>'
            f'<div class="lp-track"><div class="lp-mqr">{row_b}{row_b}</div></div></section>',
            unsafe_allow_html=True)

        # The problem
        st.markdown(
            '<section class="lp lp-problem"><div class="lp-wrap"><div class="lp-mono">The recruiting problem</div>'
            '<div class="lp-statement" role="text"><span>Finding a posting is only the beginning.</span><span>You still have to check eligibility,</span>'
            '<span>confirm the deadline, choose a résumé</span><span class="blue">and find someone at the company to ask.</span></div>'
            '<div class="lp-figures"><div><div class="lp-mono">Median job applications per graduate</div><div class="lp-nums">'
            '<div><div class="lp-num" style="color:#9A9DA6">6</div><div>Class of 2024</div></div>'
            '<svg width="48" height="24" viewBox="0 0 48 24" fill="none" stroke="#0B0D12" stroke-width="1.5" aria-hidden="true"><path d="M0 12h44M36 4l8 8-8 8"/></svg>'
            '<div><div class="lp-num">10</div><div>Class of 2025</div></div></div></div>'
            '<p>More applications means the same screening repeated across more employers. For international students, '
            'sponsorship language varies from posting to posting, so each one takes longer to read. '
            '<a href="https://www.naceweb.org/" target="_blank" rel="noopener">Source: NACE 2025 Student Survey</a></p></div></div></section>',
            unsafe_allow_html=True)

        # How it works
        top_rows = [row(name, f"{counts[name]} open listings · refreshed {day}", "OK") for name in logos[:3]]
        top_rows.append(row("Employer not named", f"{unnamed} postings · open the posting to confirm", "CHECK", "ns")
                        if unnamed else row("All postings", "Employer named on every listing", "OK"))
        steps = [
            step(96, "dark", "01", "FIND", "Every morning, one list.",
                 "A scheduled job collects published listings from employer career sites and job feeds. Reruns never create duplicates, "
                 "and a failed source keeps its last good results.", ["Career sites", "Job feeds", "Daily refresh"], top_rows),
            step(120, "light", "02", "READ", "Four fields, in the employer’s words.",
                 "Each posting is read for role, sponsorship, years of experience and due date. Missing details show as “Not stated”, "
                 "and the original wording stays visible.", ["Role", "Sponsorship", "Experience", "Due date"],
                 [row("Role", "Corporate Strategy MBA Intern", "EXTRACTED"), row("Sponsorship", "No wording in posting", "NOT STATED", "ns"),
                  row("Experience", "No wording in posting", "NOT STATED", "ns"), row("Due date", "Employer wording, e.g. “rolling”", "AS WRITTEN")]),
            step(144, "dark", "03", "MATCH", "The résumé that fits, with the reason.",
                 "Your résumé is compared with each role’s skills and responsibilities. Every fit label lists the evidence behind it, "
                 "and the choice stays yours.", ["Fit label", "Evidence", "Your choice"],
                 [row("Strong fit", "Finance interest · 4 shared skills", "RECOMMENDED"), row("Possible fit", "Location matches, fewer shared skills", "ALTERNATIVE", "ns")]),
            step(168, "light", "04", "PLAN", "A week you can actually finish.",
                 "Tell us how many coffee chats and roles fit your week. You get a day-by-day checklist, alumni to contact with a message "
                 "ready to copy, and a tracker for every application.", ["Weekly plan", "Alumni outreach", "Tracker"],
                 [row("Mon · Review this week’s roles", "10 roles ranked for your goals", "30 MIN"),
                  row("Tue · Message 3 alumni", "Fictional demo records", "READY"),
                  row("Wed · Tailor your résumé", "For your top role", "45 MIN", "ns")]),
        ]
        st.markdown(
            '<section class="lp lp-method" id="method"><div class="lp-wrap"><div class="lp-method-head"><h2>How it works</h2>'
            '<p>Four steps, from today’s postings to this week’s plan. Keep scrolling: each one slides over the last.</p></div>'
            + "".join(steps) + '</div></section>', unsafe_allow_html=True)

        words = "".join(f"<span>{w}{STAR}</span>" for w in ["Sponsorship", "Deadlines", "Résumé fit", "Alumni", "Weekly plan"] * 2)
        st.markdown(f'<section class="lp-band" aria-label="What each listing shows"><div>{words}</div></section>', unsafe_allow_html=True)

        st.markdown(
            '<section class="lp lp-trust" id="trust"><div class="lp-wrap"><div class="lp-mono">Data and trust</div>'
            '<h2>Careful with the details that decide an application.</h2><div class="lp-cols">'
            '<div><div class="n">01</div><h3>Sponsorship only when stated</h3><p>A role carries the “Sponsorship offered” label only when '
            'the employer’s own wording supports it. That wording sits next to the label.</p></div>'
            '<div><div class="n">02</div><h3>“Not stated” means not stated</h3><p>When a posting leaves a detail out, the list says so. '
            'Qualifiers like “preferred” and “rolling” are kept as written.</p></div>'
            '<div><div class="n">03</div><h3>You stay in control</h3><p>The assistant recommends. You choose the résumé, submit the '
            'application and decide whom to contact.</p></div></div></div></section>',
            unsafe_allow_html=True)

        with st.container(key="lp-cta"):
            st.markdown('<div class="lp"><h2>Start your week with the right list.</h2></div>', unsafe_allow_html=True)
            with st.container(key="lp-start-cta", width="content"):
                st.page_link(pages[start_page], label=start_label, query_params=qp)

        st.markdown('<footer class="lp-footer"><span>Internship Assistant · Applied AI Lab, Georgetown McDonough</span>'
                    '<span>Course prototype. Public job postings; fictional students and alumni.</span></footer>',
                    unsafe_allow_html=True)
