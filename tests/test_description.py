import unittest

from services.description import clean_title, paragraphs

GOOGLE_PAGE = """## MBA Intern, 2027

- *link*Copy link
- *email*Email a friend

*corporate\\_fare*Google

*place*Shanghai, China

*bar\\_chart*Intern & Apprentice

*info\\_outline*

To be eligible for this program, candidates must be available to work full-time for 10-12 weeks during 2027 summer.
1\\. In the "Resume Section:" attach an updated CV or resume.

![Banner](https://example.invalid/banner.png)
[Apply Now](https://example.invalid/apply)

### Minimum qualifications:

- Currently enrolled in a MBA program.
- SQL
"""


class DescriptionTests(unittest.TestCase):
    def test_page_clutter_is_removed(self):
        paras = paragraphs(GOOGLE_PAGE, "MBA Intern, 2027 — Google Careers")
        text = " ".join(paras)
        for junk in ("Copy link", "Email a friend", "corporate", "bar_chart", "Shanghai, China", "Intern & Apprentice", "Apply Now", "banner", "\\"):
            self.assertNotIn(junk, text)
        self.assertEqual(paras[0], "To be eligible for this program, candidates must be available to work full-time for 10-12 weeks during 2027 summer.")
        self.assertIn('1. In the "Resume Section:" attach an updated CV or resume.', paras)
        self.assertIn("Minimum qualifications:", paras)
        self.assertIn("• Currently enrolled in a MBA program.", paras)
        self.assertIn("• SQL", paras)  # short bullets are kept

    def test_feed_text_and_limits(self):
        long = ("Sentence number one is here. " * 60).strip()
        paras = paragraphs(long, limit=500)
        self.assertTrue(all(len(p) <= 700 for p in paras))
        self.assertLessEqual(sum(len(p) for p in paras), 505)
        self.assertEqual(paragraphs(""), [])
        self.assertEqual(paragraphs("Not stated — eligibility screening not yet connected."), [])

    def test_clean_title(self):
        self.assertEqual(clean_title("MBA Intern, 2027 — Google Careers", "Google"), "MBA Intern, 2027")
        self.assertEqual(clean_title("Summer 2027 Intern: Global Finance Intern - Myworkdayjobs.com"), "Summer 2027 Intern: Global Finance Intern")
        self.assertEqual(clean_title("Grad Intern - Oncology (Summer 2027) Jobs at Amgen in United States - Remote", "Amgen"), "Grad Intern - Oncology (Summer 2027)")
        self.assertEqual(clean_title("Marketing Strategy MBA Intern (Summer 2027) | Formlabs", "Formlabs"), "Marketing Strategy MBA Intern (Summer 2027)")
        self.assertEqual(clean_title("Product - Growth Intern", "Acme"), "Product - Growth Intern")  # ordinary dashes stay


if __name__ == "__main__":
    unittest.main()


class LocationHintTests(unittest.TestCase):
    def test_hints(self):
        from services.description import location_hint
        from tests.test_description import GOOGLE_PAGE
        self.assertEqual(location_hint(GOOGLE_PAGE), "Shanghai, China")
        self.assertEqual(location_hint("Role\nLocation: Washington, DC\nMore"), "Washington, DC")
        self.assertEqual(location_hint("No place here"), "")
