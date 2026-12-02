import unittest
from services.discovery import normalize

class TestDiscovery(unittest.TestCase):
    def test_intern(self):
        j=normalize("Greenhouse","example","Example",{"id":123,"title":"MBA Intern","absolute_url":"https://example.invalid/job","location":{"name":"DC"},"content":"<p>Research</p>"})
        self.assertEqual(j["id"],"greenhouse:example:123")
        self.assertEqual(j["sponsorship"],"Not stated")
        self.assertEqual(j["description"],"Research")
    def test_nonintern(self):
        self.assertIsNone(normalize("Greenhouse","example","Example",{"title":"International Sales Manager"}))
