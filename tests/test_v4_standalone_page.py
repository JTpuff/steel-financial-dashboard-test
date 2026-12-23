from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]

class V4StandalonePageTests(unittest.TestCase):
    def test_entrypoint_and_safe_feeds(self):
        page=(ROOT/'v4.html').read_text(encoding='utf-8')
        for required in ('config/v4_target_companies.json','data/v4_verified_observations.json','2006','Verified','Download filtered coverage CSV','Data unavailable:'):
            self.assertIn(required,page)
        self.assertNotIn('Math.random',page)
        self.assertIn('escapeHtml',page)
        self.assertIn('csvSafe',page)

if __name__=='__main__': unittest.main()
