# MBA Launchpad

ChatGPT Sites Worker for MBA recruiting. Sign in with ChatGPT to set recruiting goals, track daily actions, and save a private PDF or text résumé. Use **Try demo** to explore the dashboard without saving personal data.

Run `node scripts/build.mjs` to produce the deployable Worker in `dist`. The hosting manifest binds an R2 bucket named `BUCKET` for profiles, completion markers, and revised résumés. Sites supplies the authenticated user ID to the Worker.

Set `OPENAI_API_KEY` as a Sites runtime secret to enable opt-in draft review. The optional `OPENAI_MODEL` variable defaults to `gpt-4.1-mini`. Without the key, the résumé page offers a static review checklist.

Job leads rotate from the repository’s public inventory snapshot and should be confirmed on the source site. Coffee-chat leads link to LinkedIn people searches. The current release provides the daily batch in the dashboard.
