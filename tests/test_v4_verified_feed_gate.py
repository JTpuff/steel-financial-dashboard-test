import json
import tempfile
import unittest
from pathlib import Path
from scripts.v4_verified_feed_gate import validate


class VerifiedFeedGateTests(unittest.TestCase):
    def check(self, rows):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'feed.json'
            p.write_text(json.dumps(rows), encoding='utf-8')
            return validate(p)

    def test_empty_feed_valid_but_no_verified_coverage(self):
        self.assertEqual(self.check([]), 0)

    def test_valid_observation(self):
        row = {'status':'Verified','source_url':'https://<scrubbed-url-domain>/report.pdf','pdf_page':1,'company_id':'hebei','fiscal_year':2024,'metric':'revenue','value':100,'unit':'CNY'}
        self.assertEqual(self.check([row]), 1)
        for field, invalid in [('status','Candidate'),('source_url','http://<scrubbed-url-domain>/x.pdf'),('pdf_page',0)]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.check([{**row, field: invalid}])
        with self.assertRaises(ValueError):
            self.check([row, row])


if __name__ == '__main__':
    unittest.main()
