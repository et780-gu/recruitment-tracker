"""A loading screen that reports what the app is actually doing, game style.

app.py creates one Loader per run and hands it to build(). The overlay is drawn only when the
run does real work: the first run of a session, a new job inventory, or ranking roles again
after goals or the resume change (build() calls activate() for those). Ordinary clicks,
scrolling and page switches never draw it. Even then it fades in only after a short wait, and
each later step continues the same fade (a negative animation delay) so the overlay never
flickers back to transparent between steps.
"""
import time
from html import escape

import streamlit as st

from views.brand import wave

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


PIXELS = ("#05163D", "#13306E", "#1A40A0", "#2251FF", "#0B1F4B", "#2251FF", "#1A40A0", "#13306E")  # the deck's wave colours


def _html(start, pct, stage, label, detail, wait, tip):
    filled = round(SEGMENTS * pct / 100)
    blocks = "".join(
        f'<i class="ia-seg {"on" if i < filled else ("next" if i == filled else "")}"'
        f'{f" style=background:{PIXELS[i % len(PIXELS)]}" if i < filled else ""}></i>' for i in range(SEGMENTS))
    rows = "".join(
        f'<li class="{"done" if i < stage else ("now" if i == stage else "")}">'
        f'<b>{"✓" if i < stage else ("▸" if i == stage else "·")}</b>{escape(name)}</li>'
        for i, name in enumerate(STAGES))
    detail_html = f'<div class="ia-ld-detail">{escape(detail)}</div>' if detail else ""
    return f"""
<style>
[data-testid="stHeader"]{{display:none!important}}
.ia-ld{{position:fixed;top:-120px;right:0;bottom:0;left:0;padding-top:120px;z-index:1000002;background:#FFFFFF;color:#0B0D12;
  font-family:Inter,system-ui,sans-serif;overflow:hidden;animation:ia-ld-in .25s ease {wait:.2f}s both}}
@keyframes ia-ld-in{{from{{opacity:0}}to{{opacity:1}}}}
.ia-ld-wave{{position:absolute;left:-60px;right:-60px;bottom:-2vh;height:52vh;background:url({wave("hero")}) no-repeat center bottom/100% auto;
  animation:ia-ld-drift 7s ease-in-out infinite alternate;pointer-events:none}}
@keyframes ia-ld-drift{{from{{transform:translateX(-40px)}}to{{transform:translateX(40px)}}}}
.ia-ld-card{{position:relative;max-width:1100px;margin:0 auto;padding:9vh 48px 0;box-sizing:border-box}}
.ia-ld-kicker{{font-size:12px;font-weight:700;letter-spacing:.16em;color:#2251FF;text-transform:uppercase}}
.ia-ld-label{{margin-top:18px;font-family:'Source Serif 4',Georgia,'Times New Roman',serif;font-size:clamp(30px,4.2vw,52px);font-weight:500;line-height:1.1;color:#0B1F4B;max-width:820px}}
.ia-ld-detail{{margin-top:12px;font-size:17px;line-height:1.45;color:#4A4E58}}
.ia-ld-row{{display:flex;align-items:center;gap:20px;margin-top:34px;max-width:720px}}
.ia-ld-bar{{flex:1;display:grid;grid-template-columns:repeat({SEGMENTS},1fr);gap:3px}}
.ia-seg{{aspect-ratio:1;border-radius:2px;background:#E6EBF8}}
.ia-seg.next{{animation:ia-ld-charge .7s steps(2) infinite}}
@keyframes ia-ld-charge{{from{{background:#E6EBF8}}to{{background:#BECDF5}}}}
.ia-ld-pct{{font-family:'JetBrains Mono',ui-monospace,monospace;font-size:26px;font-weight:600;color:#2251FF;min-width:72px;text-align:right}}
.ia-ld-stages{{list-style:none;margin:20px 0 0;padding:0;display:flex;flex-wrap:wrap;gap:6px 18px;
  font-family:'JetBrains Mono',ui-monospace,monospace;font-size:12px;letter-spacing:.06em;text-transform:uppercase}}
.ia-ld .ia-ld-stages li{{margin:0;padding:0;font-size:12px;line-height:1.5;color:#9AA0AE}}
.ia-ld-stages li b{{display:inline-block;width:14px;font-weight:600}}
.ia-ld .ia-ld-stages li.done{{color:#1A40A0}} .ia-ld .ia-ld-stages li.now{{color:#0B0D12}}
.ia-ld-tip{{margin-top:22px;font-size:14px;line-height:1.45;color:#5B5F6A;max-width:620px}}
@media (max-width:640px){{ .ia-ld-card{{padding:7vh 22px 0}} .ia-ld-wave{{height:34vh;background-size:180% auto;left:-30px;right:-30px}}
  .ia-ld-row{{gap:12px}} .ia-ld-pct{{font-size:20px;min-width:52px}} }}
</style>
<div class="ia-ld" role="status" aria-live="polite" aria-label="Loading: {escape(label)}, {pct} percent">
 <div class="ia-ld-wave" aria-hidden="true"></div>
 <div class="ia-ld-card">
  <div class="ia-ld-kicker">Internship Assistant &nbsp;|&nbsp; Getting your week ready</div>
  <div class="ia-ld-label">{escape(label)}</div>{detail_html}
  <div class="ia-ld-row"><div class="ia-ld-bar">{blocks}</div><div class="ia-ld-pct">{pct}%</div></div>
  <ul class="ia-ld-stages">{rows}</ul>
  <div class="ia-ld-tip">{escape(tip)}</div>
 </div>
</div>"""


class Loader:
    def __init__(self, active=False, delay=DELAY):
        self.t0 = time.perf_counter()
        self.slot = st.empty()
        self.active = active
        self.drawn = False
        self.pct = 0
        self.last = None
        self.delay = delay
        self.tip = TIPS[int(time.time() // 8) % len(TIPS)]

    def activate(self):
        """Real work is starting: show the overlay from the current step on."""
        if not self.active:
            self.active = True
            if self.last:
                self.step(*self.last)

    def step(self, pct, stage, label, detail=""):
        """Record progress: pct 0-100, stage index into STAGES, a short label and an optional detail line."""
        self.last = (pct, stage, label, detail)
        if not self.active:
            return
        # Negative once the wait has passed: the fade-in carries on instead of restarting.
        wait = self.delay - (time.perf_counter() - self.t0)
        self.slot.markdown(_html(self.pct, pct, stage, label, detail, wait, self.tip), unsafe_allow_html=True)
        self.drawn = True
        self.pct = pct

    __call__ = step

    def done(self):
        if self.drawn:
            self.slot.empty()
