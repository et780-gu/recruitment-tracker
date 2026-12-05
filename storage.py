import hashlib
import hmac
import json
import os
import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

# Records are separated by student ID. A registered user's student ID is "user-<id>".
# Passwords are never stored: only a salted PBKDF2 hash.
SCHEMA = (
    "CREATE TABLE IF NOT EXISTS applications (student TEXT, job_id TEXT, status TEXT, PRIMARY KEY(student, job_id))",
    # v2 additions: onboarding profile and goals, weekly checklist, outreach pipeline.
    "CREATE TABLE IF NOT EXISTS profiles (student TEXT PRIMARY KEY, data TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS plan_tasks (student TEXT, week TEXT, task_id TEXT, done INTEGER NOT NULL, PRIMARY KEY(student, week, task_id))",
    "CREATE TABLE IF NOT EXISTS contacts (student TEXT, person TEXT, stage TEXT NOT NULL, notes TEXT NOT NULL DEFAULT '', PRIMARY KEY(student, person))",
    # Accounts: one row per registered student, and sign-in tokens that keep a browser signed in.
    "CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT UNIQUE NOT NULL, salt BLOB NOT NULL, hash BLOB NOT NULL, created TEXT NOT NULL)",
    "CREATE TABLE IF NOT EXISTS sessions (token TEXT PRIMARY KEY, user_id INTEGER NOT NULL, created TEXT NOT NULL)",
)
PBKDF2_ROUNDS = 240_000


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
    """Remove every record for one student."""
    with db() as con:
        for table in ("applications", "profiles", "plan_tasks", "contacts"):
            con.execute(f"DELETE FROM {table} WHERE student=?", (student,))


def student_id(user_id):
    return f"user-{int(user_id)}"


def _hash(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ROUNDS)


def create_user(email, password):
    """Create an account and return its id. Raises ValueError if the email is already registered."""
    email = email.strip().lower()
    salt = secrets.token_bytes(16)
    with db() as con:
        if con.execute("SELECT 1 FROM users WHERE email=?", (email,)).fetchone():
            raise ValueError("An account with this email already exists. Sign in instead.")
        cur = con.execute("INSERT INTO users (email, salt, hash, created) VALUES (?,?,?,?)",
                          (email, salt, _hash(password, salt), datetime.now(timezone.utc).isoformat()))
        return cur.lastrowid


def verify_user(email, password):
    with db() as con:
        row = con.execute("SELECT id, salt, hash FROM users WHERE email=?", (email.strip().lower(),)).fetchone()
    if row and hmac.compare_digest(bytes(row["hash"]), _hash(password, bytes(row["salt"]))):
        return row["id"]
    return None


def user_email(user_id):
    with db() as con:
        row = con.execute("SELECT email FROM users WHERE id=?", (user_id,)).fetchone()
    return row["email"] if row else None


def update_email(user_id, email):
    email = email.strip().lower()
    with db() as con:
        taken = con.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()
        if taken and taken["id"] != user_id:
            raise ValueError("Another account already uses this email.")
        con.execute("UPDATE users SET email=? WHERE id=?", (email, user_id))


def new_session(user_id):
    token = secrets.token_urlsafe(24)
    with db() as con:
        con.execute("INSERT INTO sessions VALUES (?,?,?)", (token, user_id, datetime.now(timezone.utc).isoformat()))
    return token


def session_user(token):
    if not token:
        return None
    with db() as con:
        row = con.execute("SELECT user_id FROM sessions WHERE token=?", (token,)).fetchone()
    return row["user_id"] if row else None


def end_session(token):
    with db() as con:
        con.execute("DELETE FROM sessions WHERE token=?", (token,))


def delete_user(user_id):
    """Delete an account and everything saved for it."""
    delete_student(student_id(user_id))
    with db() as con:
        con.execute("DELETE FROM sessions WHERE user_id=?", (user_id,))
        con.execute("DELETE FROM users WHERE id=?", (user_id,))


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
