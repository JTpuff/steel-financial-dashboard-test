"""Financial-period compatibility checks for annual, YTD and standalone quarters."""
import re
PERIOD = re.compile(r'^(20\d{2})(A|Q[1-4]|YTD[1-4])$')

def parse(value):
    match = PERIOD.fullmatch(value) if isinstance(value, str) else None
    if not match or not 2006 <= int(match[1]) <= 2025:
        raise ValueError('Unsupported fiscal period')
    return int(match[1]), match[2]

def standalone_quarter(current, previous, current_period, previous_period):
    year, kind = parse(current_period)
    if not kind.startswith('YTD'):
        raise ValueError('Expected cumulative YTD period')
    quarter = int(kind[-1])
    if quarter == 1:
        return current if current is not None else None
    py, pkind = parse(previous_period)
    if py != year or pkind != 'YTD' + str(quarter - 1):
        raise ValueError('Incompatible YTD comparison')
    if current is None or previous is None:
        return None
    return current - previous
