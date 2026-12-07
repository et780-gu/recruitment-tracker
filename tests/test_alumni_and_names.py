import unittest
from unittest import mock

from services import alumni
from services.employer_names import display_employer
from services.published_inventory import without_duplicate_leads

HEADER = ["id", "name", "company", "title", "location", "school", "program", "class_year", "relation", "profile_url", "source", "found_on", "status"]


class AlumniSheetTests(unittest.TestCase):
    def test_rows_become_people(self):
        rows = [HEADER,
                ["li-a", "Ana Example", "Duetti", "Investment Associate", "New York", "Georgetown University", "MBA", "2023", "Georgetown alum",
                 "https://www.linkedin.com/in/ana-example", "LinkedIn search", "2026-12-07", "new"],
                ["li-a", "Ana Example", "Duetti", "dup", "", "", "", "", "", "https://www.linkedin.com/in/ana-example", "", "", "new"],
                ["li-b", "Ben Sample", "Robinhood", "", "", "", "", "", "Recruiter", "https://evil.example/phish", "", "", "new"],
                ["li-c", "Hidden Person", "Lyft", "PM", "", "", "", "", "MBA hire", "", "", "", "removed"],
                ["", "", "Lyft"]]
        people = alumni.from_rows(rows)
        self.assertEqual([p["name"] for p in people], ["Ana Example", "Ben Sample"])  # duplicate, removed and blank rows skipped
        self.assertEqual(people[0]["cls"], "MBA '23")
        self.assertEqual(people[0]["role"], "Investment Associate")
        self.assertEqual(people[1]["url"], "")  # only LinkedIn profile links are kept
        self.assertEqual(people[1]["role"], "Recruiter")
        self.assertTrue(all(p["real"] for p in people))

    def test_falls_back_to_labelled_demo(self):
        people, kind = alumni.load({})
        self.assertEqual(kind, "demo")
        self.assertTrue(people and not any(p["real"] for p in people))

    def test_reads_sheet_when_configured_and_survives_errors(self):
        secrets = {"alumni_sheet": {"spreadsheet_id": "abc"}, "gcp_service_account": {"type": "service_account"}}
        row = ["x", "Ana Example", "Duetti", "Associate", "", "", "", "", "", "", "", "", ""]
        with mock.patch.object(alumni, "fetch", return_value=[HEADER, row]):
            people, kind = alumni.load(secrets)
        self.assertEqual((kind, people[0]["name"]), ("sheet", "Ana Example"))
        with mock.patch.object(alumni, "fetch", side_effect=RuntimeError("403")):
            self.assertEqual(alumni.load(secrets)[1], "demo")
        with mock.patch.object(alumni, "fetch", return_value=[HEADER]):  # empty sheet
            self.assertEqual(alumni.load(secrets)[1], "demo")


class EmployerNameTests(unittest.TestCase):
    def test_board_slug_and_title_patterns(self):
        lever = {"company": "duetti", "title": "2027 Summer Internship (MBA) - Investment", "url": "https://jobs.lever.co/duetti/1"}
        self.assertEqual(display_employer(lever), "Duetti")
        board = {"company": "jobs.nyca.com", "title": "2027 Summer Internship (MBA) - Investment @ Duetti | NYCA Partners Job Board",
                 "url": "https://jobs.nyca.com/companies/duetti/jobs/9"}
        self.assertEqual(display_employer(board), "Duetti")
        web_lever = {"company": "jobs.lever.co", "title": "Some role", "url": "https://jobs.lever.co/clean-power-co/2"}
        self.assertEqual(display_employer(web_lever), "Clean Power Co")
        unknown = {"company": "builtin.com", "title": "MBA Intern", "url": "https://builtin.com/job/123"}
        self.assertEqual(display_employer(unknown), "Not stated")

    def test_web_leads_that_repeat_a_feed_listing_are_dropped(self):
        feed = {"id": "lever:duetti:1", "company": "duetti", "title": "2027 Summer Internship (MBA) - Investment", "url": "https://jobs.lever.co/duetti/1"}
        same_url = {"id": "web:a", "company": "jobs.lever.co", "title": "Duetti - 2027 Summer Internship (MBA) - Investment", "url": "https://jobs.lever.co/duetti/1/"}
        same_title = {"id": "web:b", "company": "jobs.nyca.com", "title": "2027 Summer Internship (MBA) - Investment @ Duetti | NYCA Partners Job Board",
                      "url": "https://jobs.nyca.com/companies/duetti/jobs/9"}
        other = {"id": "web:c", "company": "builtin.com", "title": "MBA Strategy Intern", "url": "https://builtin.com/job/5"}
        kept = without_duplicate_leads([feed, same_url, same_title, other])
        self.assertEqual([j["id"] for j in kept], ["lever:duetti:1", "web:c"])


class CompaniesListTests(unittest.TestCase):
    def test_named_active_employers_most_first(self):
        from services.coverage import companies
        jobs = [{"company": "duetti", "title": "Intern", "url": "https://jobs.lever.co/duetti/1"},
                {"company": "duetti", "title": "Intern 2", "url": "https://jobs.lever.co/duetti/2"},
                {"company": "Lyft", "title": "Intern", "url": "https://x.example/1"},
                {"company": "Lyft", "title": "Old", "url": "https://x.example/2", "active": False},
                {"company": "builtin.com", "title": "MBA Intern", "url": "https://builtin.com/job/1"}]
        self.assertEqual(companies(jobs), [{"company": "Duetti", "open_listings": 2}, {"company": "Lyft", "open_listings": 1}])


if __name__ == "__main__":
    unittest.main()


class EmployerAliasAndLogoTests(unittest.TestCase):
    def test_board_tenants_get_proper_names(self):
        for tenant, name in (("pimcareers", "PIMCO"), ("formlabsinternships", "Formlabs"), ("generalmatter", "General Matter"),
                             ("precisionaq", "Precision AQ")):
            job = {"company": tenant.title(), "title": "Intern", "url": f"https://job-boards.greenhouse.io/{tenant}/jobs/1"}
            self.assertEqual(display_employer(job), name)
        nyp = {"company": "jobs.accaglobal.com", "title": "Summer 2027 Finance Intern @ NewYork-Presbyterian Hospital | ACCA", "url": "https://jobs.accaglobal.com/job/1"}
        self.assertEqual(display_employer(nyp), "NewYork-Presbyterian")

    def test_logo_files_are_small_pngs(self):
        from pathlib import Path
        folder = Path(__file__).resolve().parent.parent / "assets" / "logos"
        files = list(folder.glob("*.png"))
        self.assertGreaterEqual(len(files), 75)
        for f in files:
            data = f.read_bytes()
            self.assertTrue(data.startswith(b"\x89PNG"), f.name)
            self.assertLess(len(data), 20000, f.name)
