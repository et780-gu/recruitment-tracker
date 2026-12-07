"""Shared screen chrome: the dark app header and the onboarding stepper, as designed."""
from views import ui
from views.context import initials, week_label

TABS = [("dashboard", "Dashboard"), ("jobs", "Jobs"), ("people", "People"), ("resume", "Résumé"), ("tracker", "Tracker")]
STEPS = ["Account", "Résumé", "Goals", "Plan"]
_SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{}</svg>'
ICONS = {
    "dashboard": _SVG.format('<path d="M3 11l9-7 9 7"/><path d="M5 10v10h14V10"/><path d="M10 20v-6h4v6"/>'),
    "jobs": _SVG.format('<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M9 7V5a2 2 0 0 1 2-2h2a2 2 0 0 1 2 2v2"/><path d="M3 13h18"/>'),
    "people": _SVG.format('<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20c.6-3.5 3.3-5.5 6.5-5.5s5.9 2 6.5 5.5"/><path d="M16 4.6a3.5 3.5 0 0 1 0 6.8"/><path d="M18 14.8c2 .7 3.2 2.5 3.5 5.2"/>'),
    "resume": _SVG.format('<path d="M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z"/><path d="M14 3v6h6"/><path d="M8 13h8M8 17h5"/>'),
    "tracker": _SVG.format('<path d="M9 6h11M9 12h11M9 18h11"/><path d="M4 6l1 1 2-2M4 12l1 1 2-2M4 18l1 1 2-2"/>'),
}


def app_header(c, active):
    tabs = [{"page": page, "label": label, "current": "page" if page == active else None,
             "icon": ICONS[page]}
            for page, label in TABS]
    return ui.render("_app_header", tabs=tabs, week=week_label(c), initials=initials(c),
                     settingsCurrent="page" if active == "settings" else None)


def onboard_header(step):
    """step counts from 0 (Account) to 3 (Plan)."""
    steps = [{"name": name, "num": i + 1, "done": i < step, "current": i == step, "todo": i > step} for i, name in enumerate(STEPS)]
    return ui.render("_onboard_header", steps=steps)

