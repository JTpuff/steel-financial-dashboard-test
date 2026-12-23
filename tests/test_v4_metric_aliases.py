import pytest
from scripts.v4_metric_aliases import normalize_candidate_metric, normalize_candidate_batch


def candidate(metric, company='hebei', period='2024A'):
    return {'company': company, 'period': period, 'metric': metric,
            'value': '-123.45', 'source_url': 'source-id', 'verification_status': 'candidate'}


@pytest.mark.parametrize('source,expected', [
    ('net_income_attributable', 'net_profit_attributable_to_parent'),
    ('operating_cash_flow', 'operating_cash_flow_net'),
    ('revenue', 'revenue'), ('total_assets', 'total_assets'),
])
def test_mapping_preserves_original_data(source, expected):
    row = candidate(source)
    mapped = normalize_candidate_metric(row)
    assert mapped['metric'] == expected
    assert mapped['value'] == row['value']
    assert mapped['source_url'] == row['source_url']
    assert mapped['verification_status'] == 'candidate'
    assert row['metric'] == source


@pytest.mark.parametrize('name', ['net_income', 'ebitda', '', None])
def test_unknown_metric_rejected(name):
    with pytest.raises(ValueError):
        normalize_candidate_metric(candidate(name))


def test_verified_record_rejected():
    row = candidate('revenue')
    row['verification_status'] = 'verified'
    with pytest.raises(ValueError):
        normalize_candidate_metric(row)


def test_collision_after_normalization_rejected():
    with pytest.raises(ValueError, match='Conflicting candidate identity'):
        normalize_candidate_batch([candidate('operating_cash_flow'), candidate('operating_cash_flow_net')])


def test_distinct_year_and_company_preserved():
    rows = [candidate('operating_cash_flow'), candidate('operating_cash_flow_net', period='2023A'),
            candidate('operating_cash_flow_net', company='baosteel')]
    assert len(normalize_candidate_batch(rows)) == 3


def test_missing_identity_and_non_list_rejected():
    with pytest.raises(ValueError):
        normalize_candidate_batch({'metric': 'revenue'})
    with pytest.raises(ValueError):
        normalize_candidate_batch([{'metric': 'revenue', 'verification_status': 'candidate'}])
