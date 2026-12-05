# AI Internship Assistant

Applied AI Lab group project. Python and Streamlit prototype for internship discovery, eligibility screening, résumé matching, alumni lookup and application tracking.

Use feature branches and pull requests. See AGENTS.md on the foundation branch for development rules. Only fictional student and alumni data may be committed. Never commit API keys or real résumés.

## App structure (v2)

The Streamlit app follows the v2 design. Visitors land on a full-page landing page (`/home`, live figures from the published inventory), then Register (`/register`, step 1 of onboarding). The rest of onboarding (base résumé, goals, weekly plan), Dashboard, Jobs, People, Résumé, Tracker and Settings sit under a dark header with page links and the demo student switch.

- `app.py` sets the theme, builds shared state and routes pages with `st.navigation`.
- `views/` has one module per page. `views/context.py` loads the public inventory, the demo student's profile and goals, and ranks roles.
- `services/plan.py` holds the weekly plan, outreach message drafts and explainable role ranking (career interests, résumé skill overlap, stated location and stated sponsorship).
- `services/presentation.py` holds the design tokens, the shared stylesheet and the logo tile.
- `storage.py` adds `profiles`, `plan_tasks` and `contacts` tables beside `applications`.
- `tests/test_app_flow.py` drives the app headlessly with Streamlit's `AppTest`.
