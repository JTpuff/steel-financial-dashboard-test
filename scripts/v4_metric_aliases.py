"""Normalize V4 candidate metric labels without changing source values or review status."""
ALIASES = {
    'revenue': 'revenue',
    'net_income_attributable': 'net_profit_attributable_to_parent',
    'net_profit_attributable_to_parent': 'net_profit_attributable_to_parent',
    'operating_cash_flow': 'operating_cash_flow_net',
    'operating_cash_flow_net': 'operating_cash_flow_net',
    'total_assets': 'total_assets',
    'total_liabilities': 'total_liabilities',
}


def normalize_candidate_metric(record):
    if not isinstance(record, dict):
        raise ValueError('Candidate record must be an object')
    name = record.get('metric')
    if name not in ALIASES:
        raise ValueError(f'Unsupported V4 candidate metric: {name!r}')
    if record.get('verification_status') != 'candidate':
        raise ValueError('Only candidate observations may be normalized here')
    result = dict(record)
    result['metric'] = ALIASES[name]
    return result


def normalize_candidate_batch(records):
    """Reject alias collisions; never deduplicate, sum, publish or promote."""
    if not isinstance(records, list):
        raise ValueError('Candidate batch must be an array')
    normalized, seen = [], set()
    for record in records:
        row = normalize_candidate_metric(record)
        company, period = row.get('company'), row.get('period')
        if not isinstance(company, str) or not company or not isinstance(period, str) or not period:
            raise ValueError('Candidate identity requires company and period')
        key = (company, period, row['metric'])
        if key in seen:
            raise ValueError(f'Conflicting candidate identity after normalization: {key}')
        seen.add(key)
        normalized.append(row)
    return normalized
