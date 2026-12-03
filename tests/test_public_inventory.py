import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from datetime import datetime, timezone, timedelta
from services import published_inventory as inventory
from services.web_discovery import candidate

class InventoryTests(unittest.TestCase):
    def test_publish_and_reload(self):
        row=dict(id="test",title="Summer 2027 MBA Marketing Intern",description="Currently pursuing an MBA degree.",company="Fictional test company",location="Not stated",url="https://example.com/jobs/test",active=True,checked=datetime.now(timezone.utc).isoformat(),verification="Test lead")
        with tempfile.TemporaryDirectory() as d, patch.object(inventory,"PATH",Path(d)/"jobs.json"):
            inventory.publish([row])
            jobs,_=inventory.load()
            self.assertEqual(jobs[0]["id"],"test")
            self.assertTrue(jobs[0]["active"])
            inventory.publish([])
            self.assertEqual(len(inventory.load()[0]),1)
    def test_candidate(self):
        row=dict(url="https://careers.example.com/jobs/123",title="Summer 2027 MBA Marketing Intern",raw_content="Currently pursuing an MBA degree.")
        self.assertIsNotNone(candidate(row))
        row["title"]="Summer 2026 MBA Marketing Intern"
        self.assertIsNone(candidate(row))
    def test_stale(self):
        row=dict(id="test",title="Summer 2027 MBA Marketing Intern",description="Currently pursuing an MBA degree.",active=True,checked=(datetime.now(timezone.utc)-timedelta(days=8)).isoformat())
        with tempfile.TemporaryDirectory() as d, patch.object(inventory,"PATH",Path(d)/"jobs.json"):
            inventory.publish([row])
            self.assertFalse(inventory.load()[0][0]["active"])

if __name__=="__main__":
    unittest.main()
