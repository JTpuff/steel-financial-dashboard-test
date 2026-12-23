"""V4 pre-verification invariants and tamper refusal tests."""
import json
import shutil
from pathlib import Path

import pytest

from scripts.audit_v4_candidate_readiness import audit

ROOT = Path(__file__).resolve().parents[1]


def test_staged_hbis_cannot_appear_verified():
    result = audit(ROOT)
    assert result['canonical_issuer_count'] == 10
    assert result['staged_hbis_candidates'] == 8
    assert result['eligible_for_verified'] == 0
    assert len(result['candidate_blockers']) == 8
    assert result['legacy_issuers_preserved'] == ['arcelormittal', 'china_oriental', 'citic_special', 'shougang']


@pytest.mark.parametrize('mutation', [
    {'verification_status': 'verified'},
    {'source_page': 7, 'source_page_status': 'checked'},
    {'ticker': '000708.SZ'},
    {'currency': 'USD'},
    {'unit': 'wan_yuan'},
    {'period_start': '2023-01-01', 'metric': 'total_assets'},
    {'reviewed_by': 'unknown'},
])
def test_mutated_candidate_is_blocked(tmp_path, mutation):
    (tmp_path / 'data').mkdir()
    (tmp_path / 'config').mkdir()
    for name in ['companies.json', 'v4_hbis_candidates_2023_2024.json']:
        shutil.copy2(ROOT / 'data' / name, tmp_path / 'data' / name)
    shutil.copy2(ROOT / 'config/v4_target_companies.json', tmp_path / 'config/v4_target_companies.json')
    path = tmp_path / 'data/v4_hbis_candidates_2023_2024.json'
    rows = json.loads(path.read_text(encoding='utf-8'))
    rows[0].update(mutation)
    path.write_text(json.dumps(rows), encoding='utf-8')
    with pytest.raises(ValueError):
        audit(tmp_path)
