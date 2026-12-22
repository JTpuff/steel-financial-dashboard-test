"""Read-only issuer migration checks against repository configuration."""
import json
from scripts.preview_v4_migration import ROOT, preview


def test_v4_preview_exact_universe_and_legacy_retention():
    source = ROOT / 'data/companies.json'
    before = source.read_bytes()
    result = preview()
    assert len(result['companies']) == 10
    assert {row['id'] for row in result['companies'] if row['data_migration_status'] == 'new_unpopulated'} == {'baotou', 'shandong', 'taiyuan', 'liuzhou'}
    assert {row['id'] for row in result['archived_legacy_issuers']} == {'arcelormittal', 'china_oriental', 'shougang', 'citic_special'}
    assert source.read_bytes() == before


def test_v4_tickers_unique():
    result = preview()
    assert len({row['ticker'] for row in result['companies']}) == 10
