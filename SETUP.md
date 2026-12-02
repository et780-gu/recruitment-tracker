# Run locally
Create a virtual environment, install requirements with pip install -r requirements.txt, then run streamlit run app.py.
Tests: python -m unittest discover -s tests.
The prototype uses three fictional student profiles, three fictional jobs and 150 fictional alumni. SQLite persists application status locally. Resume files are session-only. Do not use real student data. Shared hosted storage and authentication are not implemented; do not deploy for real users yet.
Next: connect public employer feeds, validate structured AI extraction, add evidence-based resume matching and polishing, reminders, scheduled refresh, persistent hosted storage, evaluation and demo. Coordinate via feature branches.
