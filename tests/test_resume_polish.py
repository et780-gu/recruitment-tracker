import unittest

from services.resume_polish import polish_resume


class TestResumePolish(unittest.TestCase):
    def test_chosen_posting_changes_order_and_preserves_claims(self):
        source = (
            "Experience\n"
            "- Conducted customer research.\n"
            "- I used SQL in order to reconcile 20 fictional records.\n"
            "\nEducation\nFictional MBA program"
        )
        draft, edits = polish_resume(source, "SQL and Python required.")
        self.assertEqual(
            draft,
            "Experience\n- Used SQL to reconcile 20 fictional records.\n"
            "- Conducted customer research.\n\nEducation\nFictional MBA program",
        )
        self.assertEqual(len(edits), 2)
        self.assertIn("sql", edits[0].reason)
        self.assertNotIn("Python", draft)
        marketing_draft, marketing_edits = polish_resume(source, "Customer research required.")
        self.assertIn("- Conducted customer research.\n- Used SQL", marketing_draft)
        self.assertEqual(len(marketing_edits), 1)

    def test_wrapped_bullets_and_unmatched_evidence_stay_in_place(self):
        source = "- Conducted research.\n- Built SQL reports for\n  fictional student groups."
        self.assertEqual(polish_resume(source, "SQL preferred."), (source, []))

    def test_missing_description(self):
        with self.assertRaises(ValueError):
            polish_resume("- Analyzed data.", " ")
