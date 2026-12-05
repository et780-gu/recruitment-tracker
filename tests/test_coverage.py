import unittest
from unittest import mock

from services import coverage


def job(title, desc="", active=True, families=None):
    j = {"title": title, "company": "Example", "description": desc, "active": active}
    if families:
        j["career_families"] = families
    return j


class CoverageTests(unittest.TestCase):
    def test_counts_roles_industries_and_gaps(self):
        jobs = [job("Corporate Strategy MBA Intern", "solar energy developer", families=["Corporate strategy"]),
                job("Product Manager Intern", "payments platform", families=["Product management"]),
                job("Strategy Intern", "solar", active=False, families=["Corporate strategy"])]
        rep = coverage.report(jobs, target=1)
        self.assertEqual(rep["active_listings"], 2)
        self.assertEqual(rep["roles"]["Strategy and BizOps"], 1)  # the inactive listing is not counted
        self.assertEqual(rep["industries"]["Energy and cleantech"], 1)
        self.assertEqual(rep["industries"]["Fintech"], 1)
        self.assertNotIn("Strategy and BizOps", rep["gaps"]["roles"])
        self.assertIn("Marketing", rep["gaps"]["roles"])
        self.assertIn("Healthcare", rep["gaps"]["industries"])

    def test_markdown_lists_every_category(self):
        rep = coverage.report([], target=30)
        text = coverage.markdown(rep)
        for name in list(rep["roles"]) + list(rep["industries"]):
            self.assertIn(name, text)
        self.assertIn("30 to go", text)


class DiscoveryTargetsGapsTests(unittest.TestCase):
    def test_industry_gaps_add_search_queries(self):
        import services.web_discovery as wd
        queries = []
        with mock.patch.object(wd, "request_search", side_effect=lambda q: queries.append(q) or []), \
             mock.patch("services.discovery.refresh_discovered_boards"), \
             mock.patch.object(wd, "db"):
            first = next(iter(wd.FAMILIES.items()))
            wd._discover(*first, industry_gaps=["Venture capital", "Energy and cleantech", "A", "B", "C"])
        industry = [q for q in queries if "industry employer" in q]
        self.assertEqual(len(industry), 4)  # at most four extra searches per run
        self.assertTrue(any("Venture capital" in q for q in industry))


if __name__ == "__main__":
    unittest.main()
