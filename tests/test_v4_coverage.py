from scripts.v4_coverage import build


def companies():
    return [{'id': str(i)} for i in range(10)]


def test_no_fake_coverage():
    rows = build(companies(), [{'company': '0', 'period': '2025A', 'verification_status': 'candidate'}])
    assert len(rows) == 200 and all(r['status'] == 'unavailable' for r in rows)


def test_one_verified_metric_not_complete_year():
    observation = {'company': '0', 'period': '2025A', 'verification_status': 'verified',
                   'reviewer': 'synthetic', 'reviewed_at': '2025-12-31',
                   'source_document': 'synthetic.pdf', 'source_page': 1}
    rows = build(companies(), [observation])
    matching = [r for r in rows if r['verified_observation_count']]
    assert len(matching) == 1
    assert matching[0]['status'] == 'partial_verified_observations'
    assert matching[0]['complete_financial_statements_verified'] is False


def test_unsubstantiated_verified_flag_not_counted():
    rows = build(companies(), [{'company': '0', 'period': '2025A', 'verification_status': 'verified'}])
    assert all(r['verified_observation_count'] == 0 for r in rows)
