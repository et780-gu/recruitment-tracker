"""End-to-end checks of the Streamlit app with Streamlit's headless test runner."""
import os
import tempfile
import unittest
from unittest.mock import patch

try:
    from streamlit.testing.v1 import AppTest
except ModuleNotFoundError:  # The inventory refresh job runs without Streamlit.
    AppTest = None

from storage import applications, contacts, get_profile, save_profile
from services.plan import DEFAULT_GOALS

STUDENT = "Demo student A"
APP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")


@unittest.skipIf(AppTest is None, "Streamlit not installed")
class AppFlowTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = patch.dict(os.environ, {"TRACKER_DB": os.path.join(self.tmp.name, "t.db")})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def ok(self, at):
        at.run()
        self.assertFalse(at.exception, [e.value for e in at.exception])
        return at

    def click(self, at, label):
        next(b for b in at.button if b.label == label).click()
        return self.ok(at)

    def title(self, at):
        return at.title[0].value

    def test_onboarding_flow(self):
        at = self.ok(AppTest.from_file(APP, default_timeout=60))
        self.assertEqual(self.title(at), "Welcome")
        self.click(at, "Get started")
        self.assertEqual(self.title(at), "Set up your profile")

        self.click(at, "Continue")
        self.assertIsNone(get_profile(STUDENT), "an empty name must not be saved")
        at.text_input[0].input("Jamie Test")
        self.click(at, "Continue")
        self.assertEqual(get_profile(STUDENT)["name"], "Jamie Test")
        self.assertEqual(self.title(at), "Upload your base résumé")

        self.click(at, "Use the sample résumé")
        self.click(at, "Continue")
        self.assertEqual(self.title(at), "Shape your recruiting week")

        at.number_input[0].set_value(4)
        at.pills[0].set_value(["Finance", "Corporate strategy"])
        self.ok(at)
        self.click(at, "Build my plan")
        goals = get_profile(STUDENT)["goals"]
        self.assertEqual((goals["chats"], goals["interests"]), (4, ["Finance", "Corporate strategy"]))
        self.assertEqual(self.title(at), "Your first week, Jamie")

        self.click(at, "Start my week")
        self.assertTrue(get_profile(STUDENT)["onboarded"])
        self.assertTrue(self.title(at).endswith("Jamie"))

    def test_dashboard_actions_and_pages(self):
        save_profile(STUDENT, {"name": "Jamie Test", "school": "Georgetown McDonough", "goal": "internship", "onboarded": True,
                               "goals": dict(DEFAULT_GOALS, interests=["Finance"])})
        at = self.ok(AppTest.from_file(APP, default_timeout=60))
        self.assertTrue(self.title(at).endswith("Jamie"))

        at.checkbox[0].check()
        self.ok(at)
        self.assertFalse(at.checkbox[0].value is False)
        self.click(at, "Save")
        self.assertEqual(len(applications(STUDENT)), 1)
        self.click(at, "Mark note sent")
        self.assertIn("sent", [v["stage"] for v in contacts(STUDENT).values()])

        self.click(at, "See all " + str(DEFAULT_GOALS["roles"]))
        self.assertEqual(self.title(at), "Roles for you")
        at.segmented_control[0].set_value("All roles")
        self.ok(at)
        self.click(at, "Load more")

    def test_every_page_renders(self):
        save_profile(STUDENT, {"name": "Jamie Test", "onboarded": True, "goals": DEFAULT_GOALS})
        for name, title in [("people", "People"), ("resume", "Tailor your résumé"), ("tracker", "Application tracker"),
                            ("settings", "Settings"), ("jobs", "Roles for you"), ("onboarding", None)]:
            at = AppTest.from_file(APP, default_timeout=60)
            at.session_state["_open_page"] = name
            self.ok(at)
            if title:
                self.assertEqual(self.title(at), title, name)


if __name__ == "__main__":
    unittest.main()
