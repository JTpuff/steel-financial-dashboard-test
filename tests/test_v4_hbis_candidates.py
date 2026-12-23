"""V4 HBIS candidate evidence must not silently become verified financial data."""
import json
from decimal import Decimal
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / 'data/v4_hbis_candidates_2023_2024.json'
EXPECTED = {
    ('2023A', 'revenue'): '122743948918.48',
    ('2023A', 'net_profit_attributable_to_parent'): '1083730079.72',
    ('2023A', 'operating_cash_flow_net'): '11213085443.28',
    ('2023A', 'total_assets'): '266517210934.59',
    ('2024A', 'revenue'): '121616519837.62',
    ('2024A', 'net_profit_attributable_to_parent'): '707431991.14',
    ('2024A', 'operating_cash_flow_net'): '9678206759.05',
    ('2024A', 'total_assets'): '269103744306.53',
}

def test_hbis_staging_has_exact_distinct_unverified_facts():
    rows = json.loads(DATA.read_text(encoding='utf-8'))
    actual = {(r['period'], r['metric']): r['value'] for r in rows}
    assert len(rows) == len(actual) == len(EXPECTED) == 8
    assert actual == EXPECTED
    for row in rows:
        assert row['company'] == 'hebei' and row['ticker'] == '000709.SZ'
        assert row['currency'] == 'CNY' and row['unit'] == 'yuan'
        assert row['verification_status'] == 'candidate'
        assert row['source_page'] is None and row['source_page_status'] == 'not_independently_checked'
        assert row['reviewed_by'] is None and row['reviewed_at'] is None
        assert row['scope'] == 'listed_issuer_consolidated'
        assert row['source_url'].startswith('https://static.cninfo.com.cn/finalpage/')
        assert Decimal(row['value']).is_finite()
        if row['period'] == '2023A':
            assert row['source_url'].endswith('1219869297.PDF')
            assert row['corroboration_source_url'].endswith('1223280456.PDF')
        else:
            assert row['source_url'].endswith('1223280456.PDF')
            assert row['corroboration_source_url'] is None
        if row['metric'] == 'total_assets':
            assert row['period_start'] == row['period_end']
        else:
            assert row['period_start'].endswith('-01-01')
