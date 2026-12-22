"""Coverage scaffold: absence is explicit and never converted to zero."""
def build(companies, observations, start=2006, end=2025):
    ids = [c['id'] for c in companies]
    if len(ids) != 10 or len(set(ids)) != 10:
        raise ValueError('Expected exactly ten unique issuers')
    verified = {(r['company'], int(r['period'][:4])) for r in observations
                if r.get('verification_status') == 'verified' and r.get('period', '')[:4].isdigit()}
    return [{'company': company, 'year': year, 'status': 'verified' if (company, year) in verified else 'unavailable'}
            for company in ids for year in range(start, end + 1)]
