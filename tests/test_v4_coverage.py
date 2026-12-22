from scripts.v4_coverage import build


def companies():
    return [{'id': str(i)} for i in range(10)]


def fact():
    return {'company': '0', 'period': '2025A', 'metric': 'revenue', 'verification_status': 'verified',
            'reviewer': 'synthetic', 'reviewed_at': '2025-12-31', 'source_document': 'synthetic.pdf',
            'source_page': 1, 'source_url': 'https://<scrubbed-url-domain>/synthetic.pdf'}


def test_no_fake_coverage():
    rows = build(companies(), [{**fact(), 'verification_status': 'candidate'}])
    assert len(rows) == 200 and all(r['status'] == 'unavailable' for r in rows)


def test_one_verified_metric_not_complete_year():
    rows = build(companies(), [fact()])
    matching = [r for r in rows if r['verified_observation_count']]
    assert len(matching) == 1
    assert matching[0]['status'] == 'partial_verified_observations'
    assert matching[0]['complete_financial_statements_verified'] is False


def test_duplicate_facts_not_double_counted():
    rows = build(companies(), [fact(), dict(fact())])
    assert sum(r['verified_observation_count'] for r in rows) == 1


def test_unsubstantiated_verified_flag_not_counted():
    rows = build(companies(), [{**fact(), 'source_url': None}])
    assert all(r['verified_observation_count'] == 0 for r in rows)


def test_bad_page_or_nonannual_period_rejected():
    rows = build(companies(), [{**fact(), 'source_page': True}, {**fact(), 'period': '2025Q4'}])
    assert all(r['verified_observation_count'] == 0 for r in rows)
