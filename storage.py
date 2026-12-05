import json
import sqlite3
from contextlib import contextmanager
import os

# Tables are separated by student ID. Only fictional demo students are stored.
SCHEMA = (
    "CREATE TABLE IF NOT EXISTS applications (student TEXT, job_id TEXT, status TEXT, PRIMARY KEY(student, job_id))",
    # v2 additions: onboarding profile and goals, weekly checklist, outreach pipeline.
    "CREATE TABLE IF NOT EXISTS profiles (student TEXT PRIMARY KEY, data TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS plan_tasks (student TEXT, week TEXT, task_id TEXT, done INTEGER NOT NULL, PRIMARY KEY(student, week, task_id))",
    "CREATE TABLE IF NOT EXISTS contacts (student TEXT, person TEXT, stage TEXT NOT NULL, notes TEXT NOT NULL DEFAULT '', PRIMARY KEY(student, person))",
)


@contextmanager
def db():
    con = sqlite3.connect(os.getenv("TRACKER_DB", "tracker.sqlite"))
    con.row_factory = sqlite3.Row
    try:
        with con:
            for statement in SCHEMA:
                con.execute(statement)
            yield con
    finally:
        con.close()


def save_status(student, job_id, status):
    with db() as con:
        con.execute("INSERT INTO applications VALUES (?,?,?) ON CONFLICT(student,job_id) DO UPDATE SET status=excluded.status",(student,job_id,status))


def applications(student):
    with db() as con:
        return {r["job_id"]:r["status"] for r in con.execute("SELECT job_id,status FROM applications WHERE student=?",(student,))}


def remove_application(student, job_id):
    with db() as con:
        con.execute("DELETE FROM applications WHERE student=? AND job_id=?", (student, job_id))


def save_profile(student, data):
    with db() as con:
        con.execute("INSERT INTO profiles VALUES (?,?) ON CONFLICT(student) DO UPDATE SET data=excluded.data", (student, json.dumps(data)))


def get_profile(student):
    with db() as con:
        row = con.execute("SELECT data FROM profiles WHERE student=?", (student,)).fetchone()
    return json.loads(row["data"]) if row else None


def delete_student(student):
    """Remove every record for one demo student."""
    with db() as con:
        for table in ("applications", "profiles", "plan_tasks", "contacts"):
            con.execute(f"DELETE FROM {table} WHERE student=?", (student,))


def set_task(student, week, task_id, done):
    with db() as con:
        con.execute("INSERT INTO plan_tasks VALUES (?,?,?,?) ON CONFLICT(student,week,task_id) DO UPDATE SET done=excluded.done", (student, week, task_id, int(done)))


def tasks_done(student, week):
    with db() as con:
        return {r["task_id"] for r in con.execute("SELECT task_id FROM plan_tasks WHERE student=? AND week=? AND done=1", (student, week))}


def save_contact(student, person, stage=None, notes=None):
    with db() as con:
        current = con.execute("SELECT stage, notes FROM contacts WHERE student=? AND person=?", (student, person)).fetchone()
        stage = stage or (current["stage"] if current else "suggested")
        notes = notes if notes is not None else (current["notes"] if current else "")
        con.execute("INSERT INTO contacts VALUES (?,?,?,?) ON CONFLICT(student,person) DO UPDATE SET stage=excluded.stage, notes=excluded.notes", (student, person, stage, notes))


def contacts(student):
    with db() as con:
        return {r["person"]: {"stage": r["stage"], "notes": r["notes"]} for r in con.execute("SELECT person, stage, notes FROM contacts WHERE student=?", (student,))}
