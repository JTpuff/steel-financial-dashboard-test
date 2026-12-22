"""Explicit CNY statement-unit normalization, retaining original observations."""
from decimal import Decimal, InvalidOperation
FACTORS = {'元': Decimal('1'), '人民币元': Decimal('1'), '万元': Decimal('10000'), '人民币万元': Decimal('10000'), '千元': Decimal('1000')}

def normalize(value, unit, currency):
    if currency != 'CNY' or unit not in FACTORS or isinstance(value, bool) or value is None:
        return None
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None
    if not amount.is_finite():
        return None
    return {'original_value': str(value), 'original_unit': unit, 'currency': currency,
            'normalized_value': str(amount * FACTORS[unit]), 'normalized_unit': 'CNY',
            'verification_status': 'candidate'}
