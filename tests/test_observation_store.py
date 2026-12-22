"""Synthetic observations for isolated tests; not production financial data."""
import json
import tempfile
from pathlib import Path
import pytest
from financial_models.observation_store import append


def example():
    return {'company': 'synthetic_issuer', 'metric': 'revenue', 'period': '2020A', 'value': 10,
            'currency': 'CNY', 'unit': 'CNY', 'scope': 'consolidated',
            'source_document': 'synthetic.pdf', 'source_url': 'https://<scrubbed-url-domain>/synthetic.pdf',
            'verification_status': 'candidate', 'revision': 'original'}


def test_append_idempotent_and_revision_preserved():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / 'observations.json'
        row = example()
        assert append(path, [row]) == 1
        assert append(path, [row]) == 0
        changed = {**row, 'value': 11}
        with pytest.raises(ValueError, match='conflicts'):
            append(path, [changed])
        assert len(json.loads(path.read_text())['observations']) == 1
        assert append(path, [{**changed, 'revision': 'restated'}]) == 1
        assert len(json.loads(path.read_text())['observations']) == 2


def test_verification_requires_evidence():
    with tempfile.TemporaryDirectory() as tmp:
        with pytest.raises(ValueError, match='reviewer'):
            append(Path(tmp) / 'facts.json', [{**example(), 'verification_status': 'verified'}])


def test_rejected_batch_does_not_write_partial_data():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / 'facts.json'
        with pytest.raises(ValueError):
            append(path, [example(), {**example(), 'value': None, 'revision': 'r2'}])
        assert not path.exists()
