import os
import tempfile
import unittest
from datetime import date
from unittest.mock import patch

from services.plan import DEFAULT_GOALS, fits_time, message, rank, score, week_key, weekly_plan
from storage import contacts, delete_student, get_profile, save_contact, save_profile, set_task, tasks_done


def entry(places=(("Not stated", "Not stated"),), visas=None):
    return {"places": set(places), "details": ({"Not stated"}, visas or {}, None, None)}


class PlanTests(unittest.TestCase):
    def test_week_key_is_monday(self):
        self.assertEqual(week_key(date(2026, 12, 4)), "2026-11-30")

    def test_plan_follows_goals(self):
        goals = dict(DEFAULT_GOALS, chats=5, roles=20)
        tasks = weekly_plan(goals, "Strategy Intern", ["Avery Cedarvale (Johnson & Johnson)"])
        self.assertEqual([t["id"] for t in tasks], ["mon", "tue", "wed", "thu", "fri"])
        self.assertIn("5 LinkedIn notes", tasks[0]["title"])
        self.assertIn("10", tasks[1]["title"])
        self.assertEqual(tasks[2]["detail"], "Strategy Intern")

    def test_time_check(self):
        self.assertTrue(fits_time(DEFAULT_GOALS))
        self.assertFalse(fits_time(dict(DEFAULT_GOALS, chats=8, roles=30, hours="2–4")))

    def test_messages_use_names_and_stay_short(self):
        note = message("suggested", "Avery Cedarvale", "Johnson & Johnson", "Taylor Demo", "Georgetown McDonough", "Finance")
        self.assertTrue(note.startswith("Hi Avery"))
        self.assertIn("Taylor", note)
        self.assertLessEqual(len(note), 300)
        self.assertIn("[your name]", message("met", "Avery Cedarvale", "J&J"))


class RankingTests(unittest.TestCase):
    def test_interest_and_location_raise_fit(self):
        goals = dict(DEFAULT_GOALS, interests=["Finance"], locations=["New York"])
        job = {"id": "a", "title": "Finance MBA Intern", "description": "Financial modeling and FP&A", "location": "New York, NY"}
        points, label, reasons = score(job, entry(), goals)
        self.assertGreaterEqual(points, 4)
        self.assertTrue(any("New York" in text for ok, text in reasons if ok))

    def test_unknown_location_is_not_guessed(self):
        goals = dict(DEFAULT_GOALS, locations=["Boston"])
        job = {"id": "b", "title": "Intern", "description": "", "location": "Not stated"}
        _, _, reasons = score(job, entry(), goals)
        self.assertIn((False, "Location not stated in the posting"), reasons)

    def test_stated_no_sponsorship_lowers_fit(self):
        goals = dict(DEFAULT_GOALS, sponsorship="Yes")
        job = {"id": "c", "title": "Intern", "description": "", "location": "Not stated"}
        offered = score(job, entry(visas={"Sponsorship offered": "x"}), goals)[0]
        refused = score(job, entry(visas={"Sponsorship not offered": "x"}), goals)[0]
        self.assertGreater(offered, refused)

    def test_rank_orders_by_points(self):
        goals = dict(DEFAULT_GOALS, interests=["Finance"])
        jobs = [{"id": "1", "title": "Marketing Intern", "description": "", "location": "Not stated"},
                {"id": "2", "title": "Finance Intern", "description": "financial modeling", "location": "Not stated"}]
        ranked = rank(jobs, {"1": entry(), "2": entry()}, goals)
        self.assertEqual(ranked[0][0]["id"], "2")


class V2StorageTests(unittest.TestCase):
    def test_profile_tasks_contacts_are_per_student(self):
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, {"TRACKER_DB": os.path.join(d, "t.db")}):
            save_profile("A", {"name": "Demo A", "goals": DEFAULT_GOALS})
            self.assertEqual(get_profile("A")["name"], "Demo A")
            self.assertIsNone(get_profile("B"))
            set_task("A", "2026-11-30", "mon", True)
            set_task("A", "2026-11-30", "tue", True)
            set_task("A", "2026-11-30", "tue", False)
            self.assertEqual(tasks_done("A", "2026-11-30"), {"mon"})
            save_contact("A", "Avery Cedarvale", "sent")
            save_contact("A", "Avery Cedarvale", notes="Asked about the team")
            self.assertEqual(contacts("A")["Avery Cedarvale"], {"stage": "sent", "notes": "Asked about the team"})
            self.assertEqual(contacts("B"), {})
            delete_student("A")
            self.assertIsNone(get_profile("A"))
            self.assertEqual(contacts("A"), {})


if __name__ == "__main__":
    unittest.main()
