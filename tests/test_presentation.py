import unittest
from unittest.mock import patch
import sys
from types import SimpleNamespace
from services.employer_names import display_employer

# The inventory runner intentionally has no Streamlit dependency.
try:
    import streamlit
except ModuleNotFoundError:
    with patch.dict(sys.modules, {"streamlit": SimpleNamespace(markdown=lambda *args, **kwargs: None)}):
        from services.presentation import role_header
else:
    from services.presentation import role_header

class PresentationTests(unittest.TestCase):
    @patch("services.presentation.st.markdown")
    def test_untrusted_job_content_is_escaped(self, markdown):
        role_header({"title":"<script>alert(1)</script>","company":"<img>","location":"A & B","verification":"<b>lead</b>","checked":"2026-12-03"},["<tag>"])
        output="".join(call.args[0] for call in markdown.call_args_list)
        self.assertNotIn("<script>",output)
        self.assertNotIn("<img>",output)
        self.assertIn("&lt;script&gt;",output)
        self.assertIn("A &amp; B",output)
        self.assertIn("&lt;tag&gt;",output)
        self.assertIn("Application status: Check original posting",output)
        self.assertNotIn("2026-12-03",output)
        self.assertIn('aria-label="Not stated"',output)

    def test_employer_names(self):
        self.assertEqual(display_employer({"company":"jobs.intuit.com","url":"https://jobs.intuit.com/job/123"}),"Intuit")
        self.assertEqual(display_employer({"company":"www.builtinchicago.org","url":"https://www.builtinchicago.org/job/123","title":"MBA Intern - Capital One | Built In Chicago"}),"Capital One")
        self.assertEqual(display_employer({"company":"career.clemson.edu","url":"https://career.clemson.edu/jobs/123","title":"MBA Intern"}),"Not stated")
        self.assertEqual(display_employer({"company":"Formlabs","url":"https://example.com/job/123"}),"Formlabs")

if __name__ == "__main__":
    unittest.main()
