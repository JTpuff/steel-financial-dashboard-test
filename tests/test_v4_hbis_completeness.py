"""Reject silent loss or substitution of HBIS staged observations."""
import json
import shutil
from pathlib import Path

import pytest

from scripts.audit_v4_candidate_readiness import audit

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize('change', ['remove', 'substitute', 'empty'])
def test_hbis_candidate_coverage_fails_closed(tmp_path, change):
    (tmp_path / 'data').mkdir()
    (tmp_path / 'config').mkdir()
    for filename in ('companies.json', 'v4_hbis_candidates_2023_2024.json'):
        shutil.copy2(ROOT / 'data' / filename, tmp_path / 'data' / filename)
    shutil.copy2(ROOT / 'config/v4_target_companies.json', tmp_path / 'config/v4_target_companies.json')
    path = tmp_path / 'data/v4_hbis_candidates_2023_2024.json'
    rows = json.loads(path.read_text(encoding='utf-8'))
    if change == 'remove':
        rows.pop()
    elif change == 'substitute':
        rows[0]['metric'] = 'total_liabilities'
    else:
        rows = []
    path.write_text(json.dumps(rows), encoding='utf-8')
    # A substituted metric may be rejected by stock/flow validation before
    # the final coverage check. Either rejection is correct fail-closed behavior.
    with pytest.raises(ValueError):
        audit(tmp_path)
