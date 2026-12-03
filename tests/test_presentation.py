import unittest
from unittest.mock import patch
import sys
from types import SimpleNamespace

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
        self.assertIn("&lt;b&gt;lead&lt;/b&gt;",output)

if __name__ == "__main__":
    unittest.main()
