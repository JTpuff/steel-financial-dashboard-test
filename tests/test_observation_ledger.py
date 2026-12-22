"""Only synthetic observations used in these isolated tests."""
import copy
import json
from pathlib import Path
import pytest
from scripts.observation_ledger import append


def fixture():
    return dict(company='synthetic_issuer', metric='revenue', period_start='2024-01-01',
                period_end='2024-12-31', period_type='annual', scope='consolidated',
                currency='CNY', unit='yuan', value='123', source_url='https://<scrubbed-url-domain>/report',
                source_document='synthetic.pdf', source_page=12, extraction_method='manual',
                verification_status='candidate', revision='original')


def test_append_idempotent_and_conflict_safe(tmp_path):
    file = tmp_path / 'ledger.json'
    row = fixture()
    assert append(file, [row]) == 1
    original = file.read_bytes()
    assert append(file, [row]) == 0
    assert file.read_bytes() == original
    changed = {**row, 'value': '999'}
    with pytest.raises(ValueError, match='Conflicting revision'):
        append(file, [changed])
    assert file.read_bytes() == original


def test_no_automatic_verification(tmp_path):
    file = tmp_path / 'ledger.json'
    row = fixture()
    row['verification_status'] = 'verified'
    with pytest.raises(ValueError, match='reviewer'):
        append(file, [row])
    assert not file.exists()


def test_atomic_batch_and_missing_unit(tmp_path):
    file = tmp_path / 'ledger.json'
    valid = fixture()
    invalid = {**valid, 'unit': ''}
    with pytest.raises(ValueError):
        append(file, [valid, invalid])
    assert not file.exists()


def test_distinct_revisions_preserved(tmp_path):
    file = tmp_path / 'ledger.json'
    original = fixture()
    restated = {**original, 'revision': 'restated-1', 'value': '124'}
    assert append(file, [original, restated]) == 2
    assert len(json.loads(file.read_text())) == 2
