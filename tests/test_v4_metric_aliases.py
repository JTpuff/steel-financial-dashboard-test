"""Candidate alias mapping must preserve data provenance and status."""
import pytest

from scripts.v4_metric_aliases import normalize_candidate_metric


@pytest.mark.parametrize('source,expected', [
    ('net_income_attributable', 'net_profit_attributable_to_parent'),
    ('operating_cash_flow', 'operating_cash_flow_net'),
    ('revenue', 'revenue'),
    ('total_assets', 'total_assets'),
])
def test_aliases_preserve_original_record(source, expected):
    row = {'metric': source, 'value': '-123.45', 'unit': 'yuan',
           'source_url': 'source-id', 'verification_status': 'candidate'}
    normalized = normalize_candidate_metric(row)
    assert normalized['metric'] == expected
    assert normalized['value'] == row['value']
    assert normalized['source_url'] == row['source_url']
    assert normalized['verification_status'] == 'candidate'
    assert row['metric'] == source


@pytest.mark.parametrize('metric', ['net_income', 'ebitda', '', None])
def test_unknown_metrics_fail_closed(metric):
    with pytest.raises(ValueError):
        normalize_candidate_metric({'metric': metric, 'verification_status': 'candidate'})


def test_verified_record_cannot_be_rewritten():
    with pytest.raises(ValueError):
        normalize_candidate_metric({'metric': 'revenue', 'verification_status': 'verified'})
