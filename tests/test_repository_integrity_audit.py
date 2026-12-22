"""Synthetic fixtures only; no production financial data."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from scripts.audit_repository_integrity import audit


class IntegrityAuditTests(unittest.TestCase):
    def test_hashes_and_counts_without_modification(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'data').mkdir()
            payload = b'{"records": [{"synthetic": true}]}'
            file = root / 'data' / 'fixture.json'
            file.write_bytes(payload)
            before = file.read_bytes()
            result = audit(root)
            self.assertEqual(result['file_count'], 1)
            self.assertEqual(result['files'][0]['sha256'], hashlib.sha256(payload).hexdigest())
            self.assertEqual(result['files'][0]['array_lengths']['records'], 1)
            self.assertEqual(file.read_bytes(), before)

    def test_corrupt_pdf_flagged_not_removed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'reports').mkdir()
            pdf = root / 'reports' / 'synthetic.pdf'
            pdf.write_bytes(b'%PDF-1.4\ntruncated')
            result = audit(root)
            self.assertTrue(result['files'][0]['pdf_header_valid'])
            self.assertFalse(result['files'][0]['pdf_trailer_present'])
            self.assertTrue(pdf.exists())


if __name__ == '__main__':
    unittest.main()
