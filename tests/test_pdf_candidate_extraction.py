"""Synthetic malformed PDF fixtures only, never issuer financial observations."""
import json
import tempfile
from pathlib import Path
import pytest
from scripts.pdf_candidate_extraction import inspect_pdf, save_candidate


def test_truncated_pdf_quarantined():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / 'synthetic.pdf'
        path.write_bytes(b'%PDF-1.7\ntruncated')
        record = inspect_pdf(path, 'synthetic', 'https://<scrubbed-url-domain>/report.pdf')
        assert record['verification_status'] == 'candidate'
        assert record['review_required'] is True
        assert record['errors'] == ['Invalid or truncated PDF']
        assert record['pages'] == []


def test_candidate_never_overwritten_or_promoted():
    with tempfile.TemporaryDirectory() as tmp:
        dest = Path(tmp) / 'candidate.json'
        record = {'verification_status': 'candidate', 'review_required': True}
        save_candidate(dest, record)
        assert json.loads(dest.read_text()) == record
        with pytest.raises(FileExistsError):
            save_candidate(dest, record)
        with pytest.raises(ValueError):
            save_candidate(Path(tmp) / 'verified.json', {**record, 'verification_status': 'verified'})
