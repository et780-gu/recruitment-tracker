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


class TestAshbyAndSavedBoards(unittest.TestCase):
    def test_ashby_listing(self):
        item = {"id": "a1b2", "title": "MBA Summer Intern, Strategy", "jobUrl": "https://jobs.ashbyhq.com/example/a1b2",
                "location": "New York, NY", "descriptionPlain": "Work with the strategy team.", "isListed": True}
        j = normalize("Ashby", "example", "Example", item)
        self.assertEqual(j["id"], "ashby:example:a1b2")
        self.assertEqual(j["location"], "New York, NY")
        self.assertEqual(j["url"], "https://jobs.ashbyhq.com/example/a1b2")
        self.assertEqual(j["sponsorship"], "Not stated")

    def test_ashby_unlisted_and_missing_location(self):
        base = {"id": "x", "title": "Summer Intern", "jobUrl": "https://jobs.ashbyhq.com/example/x", "descriptionPlain": "Role"}
        self.assertIsNone(normalize("Ashby", "example", "Example", dict(base, isListed=False)))
        self.assertEqual(normalize("Ashby", "example", "Example", base)["location"], "Not stated")

    def test_saved_boards_round_trip(self):
        import tempfile
        from pathlib import Path
        from unittest import mock
        import services.discovery as d
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(d, "SAVED_BOARDS", Path(tmp) / "boards.json"):
            self.assertEqual(d.saved_boards(), [])
            d.save_boards([("Ashby", "example", "Example"), ("Greenhouse", "stripe", "Stripe"), ("Bogus", "x", "X")])
            d.save_boards([("Ashby", "example", "Renamed")])
            self.assertEqual(d.saved_boards(), [("Ashby", "example", "Example")])  # known boards and bad providers are skipped
