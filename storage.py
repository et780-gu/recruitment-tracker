import sqlite3
from contextlib import contextmanager
import os

@contextmanager
def db():
    con = sqlite3.connect(os.getenv("TRACKER_DB", "tracker.sqlite"))
    con.row_factory = sqlite3.Row
    try:
        with con:
            con.execute("CREATE TABLE IF NOT EXISTS applications (student TEXT, job_id TEXT, status TEXT, PRIMARY KEY(student, job_id))")
            yield con
    finally:
        con.close()

def save_status(student, job_id, status):
    with db() as con:
        con.execute("INSERT INTO applications VALUES (?,?,?) ON CONFLICT(student,job_id) DO UPDATE SET status=excluded.status",(student,job_id,status))

def applications(student):
    with db() as con:
        return {r["job_id"]:r["status"] for r in con.execute("SELECT job_id,status FROM applications WHERE student=?",(student,))}
