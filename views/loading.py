"""A loading screen that reports what the app is actually doing, game style.

app.py creates one Loader per run and hands loader.step to build(). Each step redraws a
fixed full-screen overlay with a segmented progress bar, the current stage and a stage list.
Quick runs (most clicks) finish before the overlay fades in, so it only appears when there
is real waiting: the first visit, a fresh job refresh, or a new ranking after goals change.
"""
import time
from html import escape

import streamlit as st

STAGES = ("Listings", "Your profile", "Ranking", "Alumni", "Your page")
TIPS = (
    "Tip: save a role to the tracker and its status follows you to every page.",
    "Tip: alumni at an employer are often the fastest route to a referral.",
    "Tip: the resume polisher tailors your bullets to each posting's own words.",
    "Tip: Today's list refreshes from employer job boards every 3 hours.",
    "Tip: three coffee chats a week is a steady, sustainable pace.",
)
SEGMENTS = 24
DELAY = 0.35  # seconds of work before the overlay shows, so quick runs never flash


def _html(start, pct, stage, label, detail, wait, tip):
    filled = round(SEGMENTS * pct / 100)
    blocks = "".join(
        f'<i class="ia-seg {"on" if i < filled else ("next" if i == filled else "")}"></i>' for i in range(SEGMENTS))
    rows = "".join(
        f'<li class="{"done" if i < stage else ("now" if i == stage else "")}">'
        f'<b>{"✓" if i < stage else ("▸" if i == stage else "·")}</b>{escape(name)}</li>'
        for i, name in enumerate(STAGES))
    detail_html = f'<div class="ia-ld-detail">{escape(detail)}</div>' if detail else ""
    return f"""
<style>
[data-testid="stHeader"]{{display:none!important}}
.ia-ld{{position:fixed;top:-120px;right:0;bottom:0;left:0;padding-top:120px;z-index:1000002;display:flex;align-items:center;justify-content:center;
  background:rgba(11,13,18,.94);backdrop-filter:blur(6px);color:#fff;font-family:Inter,system-ui,sans-serif;
  animation:ia-ld-in .25s ease {wait:.2f}s both}}
@keyframes ia-ld-in{{from{{opacity:0}}to{{opacity:1}}}}
.ia-ld-card{{width:min(520px,calc(100vw - 40px))}}
.ia-ld-top{{display:flex;justify-content:space-between;align-items:baseline;margin-bottom:14px}}
.ia-ld-brand{{display:flex;align-items:center;gap:10px;font-weight:600;font-size:15px}}
.ia-ld-brand span{{width:26px;height:26px;border-radius:7px;background:#2B4CFF;display:flex;align-items:center;justify-content:center}}
.ia-ld-pct{{font-family:'JetBrains Mono',ui-monospace,monospace;font-size:28px;font-weight:600;letter-spacing:.02em;color:#8FA2FF}}
.ia-ld-bar{{display:grid;grid-template-columns:repeat({SEGMENTS},1fr);gap:4px;padding:6px;border:1px solid rgba(255,255,255,.16);border-radius:10px;background:rgba(255,255,255,.03)}}
.ia-seg{{height:18px;border-radius:3px;background:rgba(255,255,255,.07)}}
.ia-seg.on{{background:linear-gradient(180deg,#8FA2FF,#2B4CFF);box-shadow:0 0 10px rgba(91,118,255,.55)}}
.ia-seg.next{{animation:ia-ld-charge .8s ease-in-out infinite alternate}}
@keyframes ia-ld-charge{{from{{background:rgba(143,162,255,.15)}}to{{background:rgba(143,162,255,.55)}}}}
.ia-ld-label{{margin-top:18px;font-size:17px;font-weight:600;line-height:1.35}}
.ia-ld-label::after{{content:"";animation:ia-ld-dots 1.2s steps(4) infinite}}
@keyframes ia-ld-dots{{0%{{content:""}}25%{{content:"."}}50%{{content:".."}}75%{{content:"..."}}}}
.ia-ld-detail{{margin-top:4px;font-size:13px;line-height:1.4;color:#B7BBC6}}
.ia-ld-stages{{list-style:none;margin:18px 0 0;padding:0;display:flex;flex-wrap:wrap;gap:6px 16px;
  font-family:'JetBrains Mono',ui-monospace,monospace;font-size:12px;letter-spacing:.04em;text-transform:uppercase;color:#6B7080}}
.ia-ld .ia-ld-stages li{{margin:0;padding:0;font-size:12px;line-height:1.5;color:#7A7F8E}}
.ia-ld-stages li b{{display:inline-block;width:14px;font-weight:600}}
.ia-ld .ia-ld-stages li.done{{color:#7FD1A8}} .ia-ld .ia-ld-stages li.now{{color:#FFFFFF}}
.ia-ld-tip{{margin-top:26px;padding-top:14px;border-top:1px solid rgba(255,255,255,.1);font-size:13px;line-height:1.45;color:#8B90A0}}
</style>
<div class="ia-ld" role="status" aria-live="polite" aria-label="Loading: {escape(label)}, {pct} percent">
 <div class="ia-ld-card">
  <div class="ia-ld-top">
   <div class="ia-ld-brand"><span><svg width="13" height="13" viewBox="0 0 16 16" fill="none" stroke="#fff" stroke-width="1.8"><path d="M2 4h12M2 8h8M2 12h5"/></svg></span>Internship Assistant</div>
   <div class="ia-ld-pct">{pct}%</div>
  </div>
  <div class="ia-ld-bar">{blocks}</div>
  <div class="ia-ld-label">{escape(label)}</div>{detail_html}
  <ul class="ia-ld-stages">{rows}</ul>
  <div class="ia-ld-tip">{escape(tip)}</div>
 </div>
</div>"""


class Loader:
    def __init__(self, delay=DELAY):
        self.t0 = time.perf_counter()
        self.slot = st.empty()
        self.pct = 0
        self.delay = delay
        self.tip = TIPS[int(time.time() // 8) % len(TIPS)]

    def step(self, pct, stage, label, detail=""):
        """Show progress: pct 0-100, stage index into STAGES, a short label and an optional detail line."""
        wait = max(0.0, self.delay - (time.perf_counter() - self.t0))
        self.slot.markdown(_html(self.pct, pct, stage, label, detail, wait, self.tip), unsafe_allow_html=True)
        self.pct = pct

    def done(self):
        self.slot.empty()
