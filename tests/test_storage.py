import os
import tempfile
import unittest
from unittest.mock import patch
from storage import applications, save_status
from demo_data import ALUMNI, JOBS

class TestTracker(unittest.TestCase):
    def test_upsert_and_student_separation(self):
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, {"TRACKER_DB": os.path.join(d,"test.db")}):
            save_status("A","demo-1","Saved")
            save_status("A","demo-1","Applied")
            self.assertEqual(applications("A"),{"demo-1":"Applied"})
            self.assertEqual(applications("B"),{})
    def test_demo_records(self):
        self.assertEqual(len(ALUMNI),150)
        self.assertEqual(len({j["id"] for j in JOBS}),len(JOBS))
        self.assertTrue(all(a["email"].endswith("@example.invalid") for a in ALUMNI))
if __name__=="__main__":
    unittest.main()
