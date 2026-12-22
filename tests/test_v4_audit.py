import json
import unittest
from pathlib import Path
from scripts.audit_v4_repository import ROOT, audit

class TestV4Audit(unittest.TestCase):
    def test_exact_universe(self):
        rows = json.loads((ROOT / 'config/v4_target_companies.json').read_text())
        self.assertEqual({r['ticker'] for r in rows}, {'600019.SH','000898.SZ','000932.SZ','600010.SH','600022.SH','000709.SZ','000825.SZ','600282.SH','600808.SH','601003.SH'})

    def test_legacy_data_not_changed(self):
        path = ROOT / 'data/companies.json'
        before = path.read_bytes()
        result = audit()
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(result['target_company_years'], 200)
        self.assertEqual(set(result['missing_target_ids']), {'baotou','shandong','taiyuan','liuzhou'})
        self.assertEqual(set(result['legacy_ids_to_preserve']), {'arcelormittal','china_oriental','shougang','citic_special'})

if __name__ == '__main__':
    unittest.main()
