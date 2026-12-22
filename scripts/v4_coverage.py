"""Issuer-year coverage: one verified metric does not imply a verified full year."""

def build(companies, observations, start=2006, end=2025):
    ids = [c['id'] for c in companies]
    if len(ids) != 10 or len(set(ids)) != 10:
        raise ValueError('Expected exactly ten unique issuers')
    if start < 2006 or end > 2025 or start > end:
        raise ValueError('Invalid coverage range')
    counts = {}
    for row in observations:
        period = row.get('period')
        if row.get('verification_status') != 'verified' or not isinstance(period, str):
            continue
        if len(period) != 5 or not period[:4].isdigit() or period[-1] != 'A':
            continue
        if not all(row.get(k) for k in ('reviewer', 'reviewed_at', 'source_document', 'source_page')):
            continue
        key = (row.get('company'), int(period[:4]))
        if key[0] not in ids or not start <= key[1] <= end:
            continue
        counts[key] = counts.get(key, 0) + 1
    return [{'company': company, 'year': year,
             'status': 'partial_verified_observations' if counts.get((company, year), 0) else 'unavailable',
             'verified_observation_count': counts.get((company, year), 0),
             'complete_financial_statements_verified': False}
            for company in ids for year in range(start, end + 1)]
