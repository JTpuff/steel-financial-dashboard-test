"""Read-only audit of V4 candidate evidence; never publishes or verifies data.

Original PDF binary, page numbers and reviewer attestation require separate review.
"""
import json
from decimal import Decimal, InvalidOperation
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CANONICAL = {
    'baosteel': '600019.SS', 'anggang': '000898.SZ',
    'valin': '000932.SZ', 'baotou': '600010.SS',
    'shandong': '600022.SS', 'hebei': '000709.SZ',
    'taiyuan': '000825.SZ', 'nanjing': '600282.SS',
    'maanshan': '600808.SS', 'liuzhou': '601003.SS',
}
METRICS = frozenset({'revenue', 'net_profit_attributable_to_parent',
                     'operating_cash_flow_net', 'total_assets'})
EXPECTED_KEYS = {('hebei', period, metric)
                 for period in ('2023A', '2024A') for metric in METRICS}


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def audit(root=ROOT):
    root = Path(root)
    issuers = read_json(root / 'config/v4_target_companies.json')
    actual = {row['id']: row['yahoo_ticker'] for row in issuers}
    if len(issuers) != 10 or actual != CANONICAL:
        raise ValueError('V4 ten-issuer identity/ticker contract differs from approved target')
    legacy = read_json(root / 'data/companies.json')
    legacy_map = {row['id']: row['yahoo_ticker'] for row in legacy}
    for issuer, ticker in actual.items():
        if issuer in legacy_map and legacy_map[issuer] != ticker:
            raise ValueError('Legacy/V4 ticker conflict: ' + issuer)
    rows = read_json(root / 'data/v4_hbis_candidates_2023_2024.json')
    if not isinstance(rows, list):
        raise ValueError('Candidate feed must be an array')
    seen = set()
    issues = []
    for row in rows:
        key = (row.get('company'), row.get('period'), row.get('metric'))
        if key in seen:
            raise ValueError('Duplicate candidate identity: ' + str(key))
        seen.add(key)
        if row.get('company') != 'hebei' or row.get('ticker') != actual['hebei']:
            raise ValueError('Candidate issuer identity mismatch')
        if row.get('verification_status') != 'candidate':
            raise ValueError('Candidate must remain unverified')
        if row.get('currency') != 'CNY' or row.get('unit') != 'yuan' or row.get('scope') != 'listed_issuer_consolidated':
            raise ValueError('Unreconciled currency/unit/scope')
        try:
            number = Decimal(row['value'])
        except (InvalidOperation, KeyError, TypeError) as exc:
            raise ValueError('Invalid original-unit amount') from exc
        if not number.is_finite():
            raise ValueError('Non-finite amount')
        period = row.get('period')
        if period not in {'2023A', '2024A'}:
            raise ValueError('Unexpected period')
        year = period[:4]
        if row.get('period_end') != year + '-12-31':
            raise ValueError('Invalid fiscal end')
        is_stock = row.get('metric') == 'total_assets'
        if row.get('period_type') != ('year_end_stock' if is_stock else 'annual'):
            raise ValueError('Stock/flow classification mismatch')
        if row.get('period_start') != (year + '-12-31' if is_stock else year + '-01-01'):
            raise ValueError('Stock/flow date mismatch')
        source = row.get('source_url', '')
        expected_source = '1219869297.PDF' if year == '2023' else '1223280456.PDF'
        if not source.startswith('https://<scrubbed-url-domain>/finalpage/') or not source.endswith(expected_source):
            raise ValueError('Not the designated original fiscal-year report')
        if year == '2023' and not str(row.get('corroboration_source_url', '')).endswith('1223280456.PDF'):
            raise ValueError('Missing 2024 comparative corroboration')
        if year == '2024' and row.get('corroboration_source_url') is not None:
            raise ValueError('Unexpected comparative source')
        if row.get('source_page') is not None or row.get('source_page_status') != 'not_independently_checked':
            raise ValueError('Physical PDF page must not be assumed checked')
        if row.get('reviewed_by') is not None or row.get('reviewed_at') is not None:
            raise ValueError('Unauthorised reviewer claim on staged candidate')
        issues.append({'candidate': '/'.join(key), 'status': 'blocked_from_verified',
                       'remaining': ['physical_pdf_page_not_checked', 'independent_review_missing']})
    if seen != EXPECTED_KEYS:
        missing = sorted(EXPECTED_KEYS - seen)
        unexpected = sorted(seen - EXPECTED_KEYS)
        raise ValueError(f'Incomplete or unexpected HBIS metric coverage: missing={missing}, unexpected={unexpected}')
    return {'canonical_issuer_count': len(actual), 'legacy_issuers_preserved': sorted(set(legacy_map) - set(actual)),
            'staged_hbis_candidates': len(rows), 'eligible_for_verified': 0, 'candidate_blockers': issues,
            'note': 'Read-only schema audit, not an independent verification of original PDF pages or issuer financial statements.'}


if __name__ == '__main__':
    print(json.dumps(audit(), ensure_ascii=False, indent=2))
