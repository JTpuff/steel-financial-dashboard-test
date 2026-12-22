import json
import unittest
from scripts.audit_v4_repository import ROOT, audit


class TestV4Audit(unittest.TestCase):
    def test_exact_universe(self):
        rows = json.loads((ROOT / 'config/v4_target_companies.json').read_text())
        expected = {'600019.SS', '000898.SZ', '000932.SZ', '600010.SS', '600022.SS',
                    '000709.SZ', '000825.SZ', '600282.SS', '600808.SS', '601003.SS'}
        self.assertEqual({r['yahoo_ticker'] for r in rows}, expected)
        self.assertEqual({r['ticker'] for r in rows}, {ticker.split('.')[0] for ticker in expected})
        self.assertEqual(len(rows), 10)

    def test_legacy_data_not_changed(self):
        path = ROOT / 'data/companies.json'
        before = path.read_bytes()
        result = audit()
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(result['target_company_years'], 200)
        self.assertEqual(set(result['missing_target_ids']), {'baotou', 'shandong', 'taiyuan', 'liuzhou'})
        self.assertEqual(set(result['legacy_ids_to_preserve']), {'arcelormittal', 'china_oriental', 'shougang', 'citic_special'})


if __name__ == '__main__':
    unittest.main()
