import unittest

from demo_data import SAMPLE_RESUME_FULL
from services.resume_profile import checks, from_lines, parse, to_lines
from services.tailor import PLACEHOLDER, apply, suggestions


class ResumeProfileTests(unittest.TestCase):
    def test_reads_sections_and_flags_missing_end_date(self):
        found = parse(SAMPLE_RESUME_FULL)
        self.assertEqual(found["education"][1]["title"], "BA, Economics")
        self.assertEqual(found["experience"][0]["org"], "Student Venture Fund")
        self.assertEqual(checks(found), 1)
        self.assertIn("SQL", found["skills"])

    def test_edit_round_trip_fixes_the_flag(self):
        found = parse(SAMPLE_RESUME_FULL)
        text = to_lines(found, "experience").replace("2018 –", "2018 – 2021")
        self.assertEqual(checks(from_lines(found, "experience", text)), 0)


class TailorTests(unittest.TestCase):
    DESCRIPTION = "Use SQL and Excel for financial modeling and market sizing with stakeholders."

    def test_suggestions_only_reuse_resume_text(self):
        cards = suggestions(SAMPLE_RESUME_FULL, self.DESCRIPTION)
        self.assertTrue(cards)
        for card in cards:
            self.assertIn(card["block_before"], SAMPLE_RESUME_FULL)
            if card["kind"] == "NEEDS YOUR INPUT":
                self.assertIn(PLACEHOLDER, card["after"])

    def test_apply_only_accepted(self):
        cards = suggestions(SAMPLE_RESUME_FULL, self.DESCRIPTION)
        self.assertEqual(apply(SAMPLE_RESUME_FULL, cards, set()), SAMPLE_RESUME_FULL)
        changed = apply(SAMPLE_RESUME_FULL, cards, {cards[0]["id"]})
        self.assertIn(cards[0]["block_after"], changed)


if __name__ == "__main__":
    unittest.main()
