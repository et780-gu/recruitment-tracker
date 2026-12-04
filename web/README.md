# Internship Assistant: web front end (v2)

A static, multi-page front end for the personalized recruiting journey: register, upload a base résumé, set weekly goals, get a weekly plan, then work from a dashboard with jobs, people, a tracker and a résumé polisher.

Plain HTML, CSS and JavaScript. No build step, no framework, no npm. It sits beside the Streamlit app and does not change it.

Design reference: the "v2 · Personalized journey" page of the team's design canvas.

## Run it

Open `web/index.html` in a browser, or serve the repository root so logos and data load the same way they will when hosted:

```
python -m http.server 8000
# then open http://localhost:8000/web/
```

Want a clean start? Clear the site's local storage, or use **Settings › Delete my data**.

## Pages

| Page | File | What it does |
|---|---|---|
| Landing | `index.html` | Scroll story: stacked slides, endless employer marquee (real inventory and logos), scroll reveal |
| Register | `register.html` | Account details. The password is never stored in the browser |
| Upload résumé | `upload.html` | PDF or DOCX up to 5 MB, then a review of what was parsed |
| Goals | `goals.html` | Weekly pace, industries, roles, locations, sponsorship, who to contact first. Also used from Settings with `?from=settings` |
| Weekly plan | `plan.html` | Targets and a day-by-day checklist built from the goals |
| Dashboard | `dashboard.html` | Checklist, progress, roles for the week, people with drafted messages, résumé polisher |
| Jobs | `jobs.html` | This week, Saved and All roles (infinite scroll), fit reasons, posting facts, alumni |
| People | `people.html` | Five-stage pipeline with a message for each stage, history and notes |
| Tracker | `tracker.html` | Applications by status, editable status, reminders |
| Résumé polisher | `polisher.html` | Accept or skip suggestions, live preview, print to PDF, save a tailored version |
| Settings | `settings.html` | Profile, goals, résumés, notifications, download or delete data |

## Structure

```
web/
  *.html                  one file per page
  assets/css/tokens.css   colours, fonts, radii (change the look here)
  assets/css/base.css     reset, type, layout helpers
  assets/css/components.css  header, buttons, cards, badges, logo tile, tables, pipeline
  assets/css/landing.css  landing page only
  assets/js/jobs-data.js  GENERATED from data/public_jobs.json
  assets/js/demo-data.js  fictional student, alumni and résumé (labelled demo data)
  assets/js/core.js       state, matching, message drafts, weekly plan, page chrome
  assets/js/pages/*.js    one script per page
  scripts/build_data.py   builds jobs-data.js
```

Scripts are classic (not modules) so the pages also work when opened straight from disk.

## Data

**Jobs are real public postings.** `jobs-data.js` is generated from `data/public_jobs.json` using the shared helpers `services.published_inventory.load()` and `services.employer_names.display_employer()`, so employer names match the Streamlit app. Regenerate it after each inventory refresh:

```
python -m web.scripts.build_data
```

Suggested follow-up: add that command to `.github/workflows/refresh-inventory.yml` after the refresh step and commit `web/assets/js/jobs-data.js` with `data/public_jobs.json`.

Rules the front end follows (from AGENTS.md):
- Missing fields show "Not stated". "Sponsorship offered" would only appear if the source data says so.
- Postings with no clear employer show "Employer: check posting" and a "?" tile. Nothing is guessed.
- Posting text is treated as untrusted and always escaped.
- Students, alumni, résumé content and messages are fictional and labelled. A demo banner shows until someone registers.
- Résumé suggestions only reword or reorder. A suggestion that needs a new fact inserts a placeholder, and saving is blocked until the student enters a real figure or undoes it.
- The app never sends messages or applies for the student.

## Logo tile standard

Every employer logo uses `IA.logoTile(job, size)`: a white tile with a 1px border at 24, 32, 36, 44 or 56 px, the logo contained with 18% padding, and a first-letter fallback in the same tile. Logos come from `assets/logos/<slug>.png` (see `assets/logos/SOURCES.md`).

## State

Everything is stored in the browser under the localStorage key `ia.state.v1` (with an in-memory fallback). Shape:

```
{ isDemo, onboarded, user: {name, email, program, grad, goal, school},
  resume: {fileName, size}, prefs: {chats, jobs, hours, sponsor, who, industries[], roles[], locations[]},
  tasksDone: {mon, tue, ...}, saved: {jobId: {status, resume, applied, next}},
  people: {personId: {stage}}, messages: {"personId:stage": text}, notes: {personId: text},
  polisher: {accepted[], skipped[], number}, tailored: {jobId, accepted[], savedAt},
  notifications: {weekly, matches, deadlines, followups} }
```

## Connecting a back end

Every place that should call the server is marked in the code with an `// API:` comment. The calls the front end expects:

| Call | Used by |
|---|---|
| `POST /api/auth/register` | register.js |
| `POST /api/resume` (multipart) returns the parsed profile | upload.js |
| `PUT /api/preferences` | goals.js |
| `POST /api/plans` and `PUT /api/plans/current/tasks/:id` | plan.js, dashboard.js |
| `POST`, `PATCH`, `DELETE /api/applications/:jobId` | jobs.js, dashboard.js, tracker.js |
| `PATCH /api/contacts/:id` (stage, notes) | people.js, dashboard.js |
| `POST /api/resumes/tailored` | polisher.js |
| `PATCH /api/me`, `PATCH /api/me/notifications`, `DELETE /api/me` | settings.js |

Until those exist, `IA.state()` and `IA.save()` in `core.js` are the single place to swap localStorage for API calls.

## Not done yet

- Real sign-in (school SSO button is a placeholder), server storage and résumé parsing.
- Fit scores are a transparent keyword estimate from goals and posting titles, labelled as such.
- Messages are drafted from templates, not generated by a model.
- People are fictional demo records; a real alumni source is needed.

## Tests

`tests/test_web_data.py` covers the data build script and runs with the rest of the suite:

```
python -m unittest discover -s tests
```
