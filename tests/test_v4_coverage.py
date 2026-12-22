from scripts.v4_coverage import build

def test_no_fake_coverage():
    companies = [{'id': str(i)} for i in range(10)]
    rows = build(companies, [{'company': '0', 'period': '2025A', 'verification_status': 'candidate'}])
    assert len(rows) == 200 and all(r['status'] == 'unavailable' for r in rows)

def test_verified_only():
    companies = [{'id': str(i)} for i in range(10)]
    rows = build(companies, [{'company': '0', 'period': '2025A', 'verification_status': 'verified'}])
    assert sum(r['status'] == 'verified' for r in rows) == 1
