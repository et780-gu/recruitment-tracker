import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from services import web_discovery
from storage import db


class WebSearchLogTests(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.dict('os.environ', {
            'TRACKER_DB': str(Path(directory) / 'tracker.sqlite'),
        }))

    def test_diagnostics_initializes_a_fresh_database(self):
        self.assertEqual(web_discovery.diagnostics(), [])

    def test_diagnostics_recovers_database_with_only_v2_table(self):
        with db() as con:
            con.execute('CREATE TABLE web_search_log_v2 (family TEXT PRIMARY KEY, checked TEXT, returned INTEGER, accepted INTEGER, error TEXT)')
        self.assertEqual(web_discovery.diagnostics(), [])

    def test_successful_search_records_diagnostics_and_enforces_cooldown(self):
        with patch.dict(web_discovery.FAMILIES, {'Consulting': ('consultant', '')}, clear=True):
            with patch.object(web_discovery, 'request_search', return_value=[]):
                with patch('services.discovery.refresh_discovered_boards'):
                    self.assertEqual(web_discovery.discover(), [])

        row, = web_discovery.diagnostics()
        self.assertEqual((row['family'], row['returned'], row['accepted'], row['error']),
                         ('Consulting', 0, 0, None))
        with self.assertRaisesRegex(RuntimeError, '12 hours'):
            web_discovery.discover()

    def test_provider_failure_is_recorded(self):
        with patch.object(web_discovery, 'request_search', side_effect=RuntimeError('Test provider error')):
            with self.assertRaisesRegex(RuntimeError, 'Test provider error'):
                web_discovery.discover()
        row, = web_discovery.diagnostics()
        self.assertEqual(row['error'], 'Test provider error')
