"""Published financial statement values only; never network fixtures or dummy data."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.import_local_annual_statements import build, ORIENTAL, MITTAL
from scripts.common import load


def test_annual_source_table_integrity_and_scope():
    data=build()
    assert len(data)==50 and len(ORIENTAL)==7 and len(MITTAL)==3
    assert all(r[8].startswith('https://') for r in data)
    assert not any('arcelormittal-my.sharepoint' in r[8] for r in data)
    assert {(r[0],r[5]) for r in data}==(
        {('china_oriental',f'{y}A') for y in range(2019,2026)} |
        {('arcelormittal',f'{y}A') for y in range(2021,2024)})


def test_published_cny_thousands_convert_to_millions_without_rounding():
    data=build()
    amount=next(r[2] for r in data if r[0]=='china_oriental' and r[5]=='2025A' and r[1]=='revenue')
    assert amount==40413.45
    assert ORIENTAL[2023][3]==-112477


def test_source_reconciliation_and_dashboard_coverage():
    rows=load('dashboard.json')['records']
    target={(r[0],r[1],r[5]):r[2] for r in build()}
    seen=set()
    for r in rows:
        key=(r['company'],r['metric'],r['period'])
        if key in target:
            assert r['value']==target[key]
            seen.add(key)
    assert seen==set(target), f'Previously transcribed annual facts missing: {set(target)-seen}'
    actual_years={(r['company'],r['period']) for r in rows if r['period'].endswith('A')}
    reference_years={(r[0],r[5]) for r in build()}
    # Historical SEC updates legitimately expand the annual data beyond the
    # original baseline; never pin the project to a fixed observation count.
    assert reference_years.issubset(actual_years)
    for r in rows:
        if r['period'].endswith('A'):
            assert r.get('source_url','').startswith('https://')
            assert r.get('verification_status') in ('parsed','validated','published','independently_verified')
    assert not any('arcelormittal-my.sharepoint' in r.get('source_url','') for r in rows)
