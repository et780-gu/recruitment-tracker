import unittest
from services.mba_search import eligibility, classify, explore

class TestMBASearch(unittest.TestCase):
    def test_positive(self):
        j={"title":"Summer 2027 Strategy Intern","description":"Currently pursuing an MBA degree."}
        self.assertTrue(eligibility(j))
    def test_wrong_year(self):
        self.assertIsNone(eligibility({"title":"MBA Intern Summer 2026","description":"Summer 2027"}))
    def test_missing_mba(self):
        self.assertIsNone(eligibility({"title":"Summer 2027 Intern","description":"Graduate students welcome."}))
    def test_missing_term(self):
        self.assertIsNone(eligibility({"title":"MBA Intern","description":"Summer program."}))
    def test_exclusion(self):
        self.assertIsNone(eligibility({"title":"Summer 2027 MBA Intern","description":"Undergraduate students only."}))
    def test_pivot(self):
        j={"title":"Product Management Intern","description":"Customer research and prioritization."}
        self.assertIn("Product management",classify(j))
        direct,skills=explore(j,["Marketing"])
        self.assertFalse(direct)
        self.assertIn("customer research",skills)
