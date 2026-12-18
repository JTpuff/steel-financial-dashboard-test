"""Regression checks for sourced annual statements and growing dashboard coverage.

The original issuer values remain fixed; newly sourced annual periods are allowed.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.import_local_annual_statements import build, ORIENTAL, MITTAL
from scripts.common import load


def test_annual_source_table_integrity_and_scope():
    data = build()
    assert len(data) == 50 and len(ORIENTAL) == 7 and len(MITTAL) == 3
    assert all(r[8].startswith('https://') for r in data)
    assert not any('arcelormittal-my.sharepoint' in r[8] for r in data)
    assert {(r[0], r[5]) for r in data} == (
        {('china_oriental', f'{y}A') for y in range(2019, 2026)}
        | {('arcelormittal', f'{y}A') for y in range(2021, 2024)}
    )


def test_published_cny_thousands_convert_to_millions_without_rounding():
    data = build()
    amount = next(r[2] for r in data if r[0] == 'china_oriental'
                  and r[5] == '2025A' and r[1] == 'revenue')
    assert amount == 40413.45
    assert ORIENTAL[2023][3] == -112477


def test_source_reconciliation_and_dashboard_coverage():
    rows = load('dashboard.json')['records']
    assert isinstance(rows, list)
    baseline = {(r[0], r[1], r[5]): r[2] for r in build()}
    actual = {(r['company'], r['metric'], r['period']): r for r in rows}

    # Every original issuer metric must remain present with its original value.
    missing = set(baseline) - set(actual)
    assert not missing, f'Previously sourced financial observations missing: {sorted(missing)}'
    for key, expected_value in baseline.items():
        assert actual[key]['value'] == expected_value, f'Original value changed: {key}'

    # Growth in sourced years is allowed, but never a regression below baseline.
    baseline_years = {(r[0], r[5]) for r in build()}
    actual_years = {(r['company'], r['period']) for r in rows
                    if str(r.get('period', '')).endswith('A')}
    assert baseline_years.issubset(actual_years), (
        f'Previously sourced company-years missing: {sorted(baseline_years - actual_years)}'
    )

    # Every published annual record must remain attributable to a source.
    for r in rows:
        if str(r.get('period', '')).endswith('A'):
            assert isinstance(r.get('source_url'), str) and r['source_url'].startswith('https://'), (
                f'Missing annual source URL: {r.get("company")}/{r.get("period")}/{r.get("metric")}'
            )
        assert 'arcelormittal-my.sharepoint' not in (r.get('source_url') or '')
