"""Canonical V4 financial metric names for candidate import only.

This module never changes verification status or source values.
"""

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
    """Return a copy with a canonical metric; reject unsupported labels."""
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
