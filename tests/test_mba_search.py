import unittest
from services.mba_search import eligibility, masters_eligibility, summer_internship_evidence, classify, explore

class TestMBASearch(unittest.TestCase):
    def test_positive(self):
        j={"title":"Summer 2027 Strategy Intern","description":"Currently pursuing an MBA degree."}
        self.assertTrue(eligibility(j))
    def test_wrong_year(self):
        self.assertIsNone(eligibility({"title":"MBA Intern Summer 2026","description":"Summer 2027"}))
    def test_missing_mba(self):
        self.assertIsNone(eligibility({"title":"Summer 2027 Intern","description":"Graduate students welcome."}))
    def test_broader_inventory_requires_summer_evidence_without_mba_exclusions(self):
        job = {"title": "Summer 2027 Strategy Intern", "description": "Graduate students welcome."}
        self.assertEqual(summer_internship_evidence(job), "Summer 2027")
        self.assertIsNone(eligibility(job))
        for title, description in [
            ("Intern", "Start date not specified."),
            ("Summer 2028 Intern", "Summer 2027 orientation."),
            ("Summer 2027 Strategy Manager", ""),
            ("Summer 2027 Intern", "Undergraduate students only."),
            ("Summer 2027 Intern", "MBA students not eligible."),
        ]:
            with self.subTest(title=title, description=description):
                self.assertIsNone(summer_internship_evidence({"title": title, "description": description}))

    def test_masters_screen(self):
        for title, description, accepted in [
            ("Summer 2027 MBA Intern", "", True),
            ("Summer 2027 Strategy Intern", "Currently pursuing a master’s degree.", True),
            ("Summer 2027 Research Intern", "Must be enrolled in a master's or PhD program.", True),
            ("Summer 2027 PhD Intern", "Previous interns held a master's degree.", False),
            ("Summer 2027 Research Intern", "Must be pursuing a PhD. Master's students are ineligible.", False),
            ("Summer 2027 Research Intern", "Graduate students welcome.", False),
            ("Summer 2027 Research Intern", "Team members have a master's degree.", False),
            ("Summer 2027 Research Intern", "Master's degree preferred.", False),
        ]:
            with self.subTest(title=title, description=description):
                self.assertEqual(bool(masters_eligibility({"title": title, "description": description})), accepted)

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


class TestBroaderInventory(unittest.TestCase):
    def test_screen_retains_relevant_roles_and_rejects_conflicts(self):
        from services.mba_search import relevant_listing

        for title, description, expected in [
            ("Strategy Intern", "June 1–August 13, 2027.", True),
            ("MBA Marketing Intern", "Dates will be announced.", True),
            ("Summer 2027 Operations Intern", "PhD students only.", False),
            ("Summer 2027 Finance Intern", "Undergraduate students only.", False),
            ("Summer 2026 MBA Marketing Intern", "", False),
            ("Software Intern", "Summer 2027.", False),
        ]:
            with self.subTest(title=title):
                self.assertEqual(relevant_listing({"title": title, "description": description}), expected)
