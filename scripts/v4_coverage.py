"""Conservative issuer-year coverage; a verified metric never proves a full statement."""
import re

ANNUAL = re.compile(r'^(20(?:0[6-9]|1[0-9]|2[0-5]))A$')


def build(companies, observations, start=2006, end=2025):
    ids = [c['id'] for c in companies]
    if len(ids) != 10 or len(set(ids)) != 10:
        raise ValueError('Expected exactly ten unique issuers')
    if not isinstance(start, int) or not isinstance(end, int) or start < 2006 or end > 2025 or start > end:
        raise ValueError('Invalid coverage range')
    counts = {}
    seen = set()
    for row in observations:
        if not isinstance(row, dict) or row.get('verification_status') != 'verified':
            continue
        period = row.get('period')
        match = ANNUAL.fullmatch(period) if isinstance(period, str) else None
        if not match or row.get('company') not in ids:
            continue
        year = int(match.group(1))
        if not start <= year <= end:
            continue
        if not all(row.get(k) for k in ('metric', 'reviewer', 'reviewed_at', 'source_document', 'source_page', 'source_url')):
            continue
        if not isinstance(row['source_page'], int) or isinstance(row['source_page'], bool) or row['source_page'] < 1:
            continue
        # A repeated row or duplicate source fact must not inflate verified coverage.
        identity = (row['company'], year, row['metric'], row['source_document'], row['source_page'], row.get('revision', 'original'))
        if identity in seen:
            continue
        seen.add(identity)
        key = (row['company'], year)
        counts[key] = counts.get(key, 0) + 1
    return [{'company': company, 'year': year,
             'status': 'partial_verified_observations' if counts.get((company, year), 0) else 'unavailable',
             'verified_observation_count': counts.get((company, year), 0),
             'complete_financial_statements_verified': False}
            for company in ids for year in range(start, end + 1)]
