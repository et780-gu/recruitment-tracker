import unittest
from io import BytesIO
from zipfile import ZipFile

from services.resume_match import compare_skills, extract_text, skills_in


class ResumeMatchTests(unittest.TestCase):
    def test_calculates_evidence_against_description(self):
        skills = skills_in("Customer research using SQL and Tableau.")
        posting, matched = compare_skills(skills, "Customer research, SQL and Excel.")
        self.assertEqual(posting, {"customer research", "sql", "excel"})
        self.assertEqual(matched, {"customer research", "sql"})

    def test_matches_whole_words_and_normalizes_spacing(self):
        self.assertEqual(skills_in("Excellent communication. Cross‑functional work. Data\nanalysis."),
                         {"cross-functional", "data analysis"})

    def test_upload_text_and_docx(self):
        self.assertEqual(extract_text("resume.txt", b"Excel and SQL"), "Excel and SQL")
        output = BytesIO()
        with ZipFile(output, "w") as archive:
            archive.writestr("word/document.xml", '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:p><w:r><w:t>SQL and Excel</w:t></w:r></w:p></w:document>')
        self.assertEqual(extract_text("resume.docx", output.getvalue()), "SQL and Excel")

    def test_empty_text_is_unscored(self):
        with self.assertRaisesRegex(ValueError, "No selectable text"):
            extract_text("resume.txt", b"   ")
        self.assertEqual(compare_skills({"excel"}, "MBA internship"), (set(), set()))
