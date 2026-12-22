"""Synthetic-only tests of V4 non-destructive migration artifacts."""
import json
from pathlib import Path
from scripts.build_v4_universe import payload, write_atomic, ROOT


def test_actual_config_has_exact_ten_and_preserves_legacy():
    before = (ROOT / 'data/companies.json').read_bytes()
    result = payload(ROOT)
    assert len(result['companies']) == 10
    assert len(result['coverage']) == 200
    assert {r['id'] for r in result['legacy_issuers_preserved']} == {'arcelormittal', 'china_oriental', 'shougang', 'citic_special'}
    assert (ROOT / 'data/companies.json').read_bytes() == before


def test_atomic_artifact(tmp_path):
    target = tmp_path / 'v4.json'
    write_atomic(target, {'schema_version': 1, 'coverage': []})
    assert json.loads(target.read_text())['coverage'] == []
