import unittest

from services.resume_layout import blocks

RESUME = """ALEX RIVERA
Washington, DC | alex@example.edu | (202) 555-0100 | linkedin.com/in/alexrivera
EDUCATION
Georgetown University, McDonough School of Business          Washington, DC
MBA Candidate, STEM Designation                                Expected May 2027
● Merit Fellow; VP Finance, Energy & CleanTech Club
EXPERIENCE
Example Telecom Group                                           Jakarta, Indonesia
Senior Manager, Business Development                         Jan 2019 – Jul 2025
 Led a carve-out of two digital units, coordinating legal, finance and tax workstreams across
three business units and the board
- Built a pricing model adopted in 2 regions.
LEADERSHIP
Volunteer Treasurer, Community Solar Co-op                    2021 – 2023
• Managed the budget and annual audit
ADDITIONAL INFORMATION
Languages: English (fluent), Indonesian (native)
Interests: running, photography"""


class ResumeLayoutTests(unittest.TestCase):
    def test_every_section_and_line_is_kept(self):
        out = blocks(RESUME)
        kinds = [b["kind"] for b in out]
        self.assertEqual(out[0], {"kind": "name", "text": "ALEX RIVERA"})
        self.assertEqual(kinds[1], "contact")
        self.assertEqual([b["text"] for b in out if b["kind"] == "heading"], ["EDUCATION", "EXPERIENCE", "LEADERSHIP", "ADDITIONAL INFORMATION"])
        texts = " ".join(b["text"] for b in out)
        for piece in ("Merit Fellow", "Community Solar Co-op", "Managed the budget", "Languages: English", "Interests: running"):
            self.assertIn(piece, texts)

    def test_entries_bullets_and_wrapped_lines(self):
        out = blocks(RESUME)
        entries = {b["text"]: b["right"] for b in out if b["kind"] == "entry"}
        self.assertEqual(entries["Senior Manager, Business Development"], "Jan 2019 – Jul 2025")
        self.assertEqual(entries["Example Telecom Group"], "Jakarta, Indonesia")
        self.assertEqual(entries["MBA Candidate, STEM Designation"], "Expected May 2027")
        bullets = [b["text"] for b in out if b["kind"] == "bullet"]
        self.assertIn("Led a carve-out of two digital units, coordinating legal, finance and tax workstreams across "
                      "three business units and the board", bullets)  # the wrapped line joins its bullet
        self.assertIn("Built a pricing model adopted in 2 regions.", bullets)
        self.assertEqual(len(bullets), 4)

    def test_empty(self):
        self.assertEqual(blocks(""), [])


if __name__ == "__main__":
    unittest.main()
