"""End-to-end checks of the Streamlit app with Streamlit's headless test runner, plus the design-screen engine."""
import os
import tempfile
import unittest
from unittest.mock import patch

try:
    from streamlit.testing.v1 import AppTest
except ModuleNotFoundError:  # The inventory refresh job runs without Streamlit.
    AppTest = None

from storage import (applications, create_user, delete_user, end_session, get_profile, new_session, save_profile, session_user,
                     student_id, user_email, verify_user)
from services.plan import DEFAULT_GOALS

APP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
PASSWORD = "a-long-test-password"


class TempDB(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = patch.dict(os.environ, {"TRACKER_DB": os.path.join(self.tmp.name, "t.db")})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()


class AccountTests(TempDB):
    def test_register_verify_and_sessions(self):
        uid = create_user("Alex@School.edu", PASSWORD)
        self.assertEqual(user_email(uid), "alex@school.edu")
        self.assertEqual(verify_user("alex@school.edu", PASSWORD), uid)
        self.assertIsNone(verify_user("alex@school.edu", "wrong password here"))
        with self.assertRaises(ValueError):
            create_user("alex@school.edu", PASSWORD)
        token = new_session(uid)
        self.assertEqual(session_user(token), uid)
        end_session(token)
        self.assertIsNone(session_user(token))

    def test_delete_user_removes_everything(self):
        uid = create_user("sam@school.edu", PASSWORD)
        save_profile(student_id(uid), {"name": "Sam"})
        token = new_session(uid)
        delete_user(uid)
        self.assertIsNone(get_profile(student_id(uid)))
        self.assertIsNone(session_user(token))
        self.assertIsNone(verify_user("sam@school.edu", PASSWORD))


@unittest.skipIf(AppTest is None, "Streamlit not installed")
class EngineTests(unittest.TestCase):
    def test_template_engine_escapes_and_binds(self):
        from views.ui import _render, parse
        tree = parse('<b>{{t}}</b><sc-for list="{{items}}" as="x"><i onClick="{{x.act}}">{{x.n}}</i></sc-for>'
                     '<sc-if value="{{show}}">yes</sc-if><input checked="{{on}}">{{!raw}}')
        html = _render(tree, {"t": "<script>", "items": [{"n": "a&b", "act": "pick:1"}], "show": False, "on": True, "raw": "<hr>"})
        self.assertIn("&lt;script&gt;", html)
        self.assertIn('data-act="pick:1"', html)
        self.assertIn("a&amp;b", html)
        self.assertNotIn("yes", html)
        self.assertIn("<input checked>", html)
        self.assertIn("<hr>", html)

    def test_every_template_parses(self):
        from views.ui import TEMPLATES, parse, template
        for path in TEMPLATES.glob("*.html"):
            parse(template(path.stem))


@unittest.skipIf(AppTest is None, "Streamlit not installed")
class AppFlowTests(TempDB):
    def ok(self, at):
        at.run()
        self.assertFalse(at.exception, [e.value for e in at.exception])
        return at

    def open(self, page, uid=None):
        at = AppTest.from_file(APP, default_timeout=90)
        if uid:
            at.session_state["uid"], at.session_state["token"] = uid, new_session(uid)
        at.session_state["_open_page"] = page
        return self.ok(at)

    def test_landing_is_the_first_page(self):
        at = self.ok(AppTest.from_file(APP, default_timeout=90))
        self.assertEqual(at.session_state["ctx"].uid, None)
        from views.landing import page_html
        html = page_html(at.session_state["ctx"])
        self.assertIn("Your recruiting week, planned.", html)
        self.assertIn('data-arg="register"', html)
        self.assertIn(f'>{len(at.session_state["ctx"].jobs)}</dd>', html)

    def test_register_creates_an_account(self):
        at = self.open("register")
        at.button[0].click()
        self.ok(at)
        self.assertTrue(at.error, "an empty form must not register")
        at.text_input[0].input("Jamie Test")
        at.text_input[1].input("jamie@georgetown.edu")
        at.text_input[2].input("short")
        at.button[0].click()
        self.ok(at)
        self.assertIsNone(verify_user("jamie@georgetown.edu", "short"))
        at.text_input[2].input(PASSWORD)
        at.button[0].click()
        self.ok(at)
        uid = verify_user("jamie@georgetown.edu", PASSWORD)
        self.assertTrue(uid)
        profile = get_profile(student_id(uid))
        self.assertEqual((profile["name"], profile["school"]), ("Jamie Test", "Georgetown McDonough"))

    def test_signed_in_pages_need_an_account(self):
        at = self.open("dashboard")
        self.assertIn("Sign in", " ".join(m.value for m in at.markdown))

    def test_every_page_renders_for_a_student(self):
        from demo_data import SAMPLE_RESUME_FULL
        from services.resume_match import skills_in
        from services.resume_profile import parse
        uid = create_user("alex@school.edu", PASSWORD)
        save_profile(student_id(uid), {"name": "Alex Rivera", "onboarded": True, "goals_set": True,
                                       "goals": dict(DEFAULT_GOALS, functions=["Finance and corp dev"], locations=["New York"]),
                                       "resume": {"name": "r.txt", "size": 10, "kind": "TXT", "text": SAMPLE_RESUME_FULL,
                                                  "skills": sorted(skills_in(SAMPLE_RESUME_FULL)), "parsed": parse(SAMPLE_RESUME_FULL),
                                                  "uploaded": "Dec 4"}})
        for page in ["dashboard", "jobs", "people", "resume", "tracker", "settings", "upload", "goals", "plan", "today", "landing"]:
            self.open(page, uid)

    def test_onboarding_gates_the_app(self):
        uid = create_user("new@school.edu", PASSWORD)
        save_profile(student_id(uid), {"name": "New Student"})
        at = self.open("dashboard", uid)
        self.assertFalse(at.exception)
        self.assertFalse(applications(student_id(uid)))


if __name__ == "__main__":
    unittest.main()
