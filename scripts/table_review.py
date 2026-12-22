"""Conservative classification of PDF table cells; never verifies extracted facts."""
import re
YEAR = re.compile(r'(?<!\d)(20(?:0[6-9]|1\d|2[0-5]))(?!\d)')
UNIT = re.compile(r'(?:单位\s*[:：]\s*|Unit\s*[:：]\s*)(人民币元|人民币万元|万元|千元|元|RMB|CNY)', re.I)

def classify(cells, context=''):
    if not isinstance(cells, list):
        raise ValueError('Expected table rows')
    lines = [' '.join(str(x or '') for x in row) for row in cells if isinstance(row, list)]
    years = sorted(set(YEAR.findall(context + '\n' + '\n'.join(lines))))
    unit = UNIT.search(context + '\n' + '\n'.join(lines))
    scope = ('consolidated' if re.search(r'合并(?:资产负债表|利润表|现金流量表)|consolidated', context, re.I)
             else 'parent' if re.search(r'母公司(?:资产负债表|利润表|现金流量表)|parent.company', context, re.I)
             else None)
    return {'year_candidates': years, 'unit_candidate': unit.group(1) if unit else None,
            'scope_candidate': scope, 'verification_status': 'candidate',
            'review_required': True, 'cells': cells}
