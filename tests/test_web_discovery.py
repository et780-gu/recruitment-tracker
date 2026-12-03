import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from services.web_discovery import diagnostics, discover


class TestWebSearchLog(unittest.TestCase):
    def test_fresh_database_records_failed_search(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "tracker.sqlite"
            with patch.dict(os.environ, {"TRACKER_DB": str(database)}):
                self.assertEqual(diagnostics(), [])
                with patch(
                    "services.web_discovery.request_search",
                    side_effect=RuntimeError("Search unavailable"),
                ):
                    with self.assertRaisesRegex(RuntimeError, "Search unavailable"):
                        discover()
                logs = diagnostics()
                self.assertEqual(len(logs), 1)
                self.assertEqual(logs[0]["error"], "Search unavailable")
