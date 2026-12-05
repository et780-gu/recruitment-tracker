# AI Internship Assistant

Applied AI Lab group project. Python and Streamlit prototype for internship discovery, eligibility screening, résumé matching, alumni lookup and application tracking.

Use feature branches and pull requests. See AGENTS.md on the foundation branch for development rules. Only fictional student and alumni data may be committed. Never commit API keys or real résumés.

## App structure (v2)

Every screen is built from the team's Claude Design canvas. The designer's HTML lives in `views/templates/`
and is filled with live data, so the app looks exactly like the design while the existing services do the work.

- **Landing** (`/home`) is the first page, then **Register** (`/register`) and **Sign in** (`/signin`). Accounts use a salted PBKDF2
  password hash and a sign-in token in the address bar, so a reload keeps you signed in. No demo-student switch.
- **Onboarding**: Upload résumé (`/upload`, reads education, experience and skills and flags anything to check), Personalize
  (`/goals`), Weekly plan (`/plan`).
- **App**: Dashboard, Jobs, People, Résumé polisher, Tracker and Settings, as designed. **Today's list** (`/today`) is the v1
  screen: the full public inventory with every filter, evidence, résumé match and alumni. It is public; saving asks you to sign in.
- `views/ui.py` is the screen engine: a small template engine (`{{value}}` is always escaped, `<sc-for>`, `<sc-if>`) and one
  Streamlit custom component (`st.components.v2`) that renders a screen and sends clicks back to Python in a callback.
- `services/resume_profile.py` reads a résumé into sections; `services/tailor.py` turns `services/resume_polish.py` edits into
  polisher suggestions that only reorder or reword existing text (plus clearly marked number placeholders).
- `storage.py` adds `users` and `sessions` beside `profiles`, `plan_tasks`, `contacts` and `applications`.
- Tests: `python -m unittest discover -s tests` (AppTest runs every page for a signed-in student).

Hosting note: Streamlit Community Cloud's disk is not permanent, so accounts and saved data can reset when the app restarts.
A hosted database is needed before real students rely on it.
