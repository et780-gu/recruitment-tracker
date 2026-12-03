from datetime import date
import unittest

from services.job_filters import UNKNOWN, geography, posting_details


class TestPostingDetails(unittest.TestCase):
    def test_extract_requirements(self):
        job = {
            "title": "Finance Intern",
            "location": "Washington, DC; London, UK",
            "description": (
                "First-year MBA students are eligible. Minimum 3 years of work experience. "
                "CPT is accepted. Visa sponsorship is not available. "
                "Apply by January 15, 2027."
            ),
        }
        years, visas, minimum, due = posting_details(job)
        self.assertEqual(years, {"First year"})
        self.assertEqual(set(visas), {"CPT accepted", "Sponsorship not offered"})
        self.assertEqual(minimum, 3)
        self.assertEqual(due, date(2027, 1, 15))
        self.assertEqual(geography(job), {("United States", "Washington"), ("United Kingdom", "London")})

    def test_unknowns_and_negation(self):
        job = {
            "title": "MBA Intern",
            "description": "OPT is not accepted. Two years of experience preferred. Program begins June 1, 2027.",
        }
        self.assertEqual(posting_details(job), ({UNKNOWN}, {}, None, None))
        self.assertEqual(geography(job), {(UNKNOWN, UNKNOWN)})
