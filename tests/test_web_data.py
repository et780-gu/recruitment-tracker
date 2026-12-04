import unittest

from web.scripts.build_data import clean_title, location_from, record


class CleanTitleTests(unittest.TestCase):
    def test_keeps_first_segment_before_pipe(self):
        self.assertEqual(clean_title("Finance MBA Intern - Summer 2027 | San Francisco, CA, USA"), "Finance MBA Intern - Summer 2027")

    def test_drops_job_in_place_fragment(self):
        title = "Corporate Strategy MBA Intern, Summer 2027 job in Arden Hills, Minnesota | Students: LOL Internships"
        self.assertEqual(clean_title(title), "Corporate Strategy MBA Intern, Summer 2027")

    def test_drops_trailing_careers_suffix(self):
        self.assertEqual(clean_title("Summer 2027: MBA Strategic Finance Intern, Tech Eco - Intuit Careers"), "Summer 2027: MBA Strategic Finance Intern, Tech Eco")

    def test_empty_title_is_not_stated(self):
        self.assertEqual(clean_title(""), "Title not stated")


class LocationTests(unittest.TestCase):
    def test_listed_location_wins(self):
        self.assertEqual(location_from({"location": "Dallas, Texas", "title": "x job in Austin"}), "Dallas, Texas")

    def test_location_from_title_phrase(self):
        job = {"location": "Not stated", "title": "Strategy Intern job in Arden Hills, Minnesota | Careers"}
        self.assertEqual(location_from(job), "Arden Hills, Minnesota")

    def test_missing_location_stays_not_stated(self):
        self.assertEqual(location_from({"location": "", "title": "Strategy Intern"}), "Not stated")


class RecordTests(unittest.TestCase):
    def test_missing_fields_are_not_stated_and_no_student_data(self):
        job = {"id": "greenhouse:x:1", "title": "MBA Intern", "company": "Formlabs", "url": "https://boards.greenhouse.io/formlabs/jobs/1"}
        out = record(job)
        for key in ("sponsorship", "experience", "deadline", "evidence"):
            self.assertEqual(out[key], "Not stated")
        self.assertEqual(out["id"], "greenhouse:x:1")
        self.assertNotIn("student", " ".join(out).lower())


if __name__ == "__main__":
    unittest.main()
