"""Shared screen chrome: the dark app header and the onboarding stepper, as designed."""
from views import ui
from views.context import initials, week_label

TABS = [("dashboard", "Dashboard"), ("jobs", "Jobs"), ("people", "People"), ("resume", "Résumé"), ("tracker", "Tracker")]
ACTIVE = "text-decoration: none; color: #FFFFFF; background: rgba(255,255,255,0.1); padding: 9px 14px; border-radius: 8px; font-weight: 500"
IDLE = "text-decoration: none; color: #B7BBC6; padding: 9px 14px; border-radius: 8px"
AVATAR = ("width: 34px; height: 34px; border-radius: 99px; background: #8FA2FF; color: #0B0D12; display: flex; align-items: center; "
          "justify-content: center; font-weight: 700; text-decoration: none")
AVATAR_ON = ("width: 34px; height: 34px; border-radius: 99px; background: #FFFFFF; color: #0B0D12; display: flex; align-items: center; "
             "justify-content: center; font-weight: 700; text-decoration: none; box-shadow: 0 0 0 2px #8FA2FF")
STEPS = ["Account", "Résumé", "Goals", "Plan"]


def app_header(c, active):
    tabs = [{"page": page, "label": label, "style": ACTIVE if page == active else IDLE, "current": "page" if page == active else None}
            for page, label in TABS]
    return ui.render("_app_header", tabs=tabs, week=week_label(c), initials=initials(c),
                     avatar_style=AVATAR_ON if active == "settings" else AVATAR)


def onboard_header(step):
    """step counts from 0 (Account) to 3 (Plan)."""
    steps = [{"name": name, "num": i + 1, "done": i < step, "current": i == step, "todo": i > step} for i, name in enumerate(STEPS)]
    return ui.render("_onboard_header", steps=steps)

