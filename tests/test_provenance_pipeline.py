"""Fixtures here are deliberately synthetic; no mock observations enter dashboard data."""
from datetime import date
from pathlib import Path
import pytest
from scripts.import_prices import normalize,ingest
from scripts.discover_reports import discover_from_html
from scripts.assert_pipeline_health import check
from scripts.common import load


def test_sourced_price_issuer_scope_and_dates():
    companies={c['id']:c for c in load('companies.json')}
    row={'company':'baosteel','date':'2025-09-01','close':'7.5','currency':'CNY','market':'SSE','price_type':'raw_unadjusted_eod','source_url':'https://example.org/source'}
    out=normalize(row,companies,'price',date(2026,12,17))
    assert out['verification_status']=='parsed' and out['close']==7.5
    with pytest.raises(ValueError):normalize({**row,'currency':'USD'},companies,'price')
    with pytest.raises(ValueError):normalize({**row,'date':'2027-01-01'},companies,'price',date(2026,12,17))


def test_shares_never_mark_verified_without_verified_evidence():
    companies={c['id']:c for c in load('companies.json')}
    row={'company':'arcelormittal','date':'2025-09-01','count':'1000000','currency':'USD','market':'NYSE','type':'issued_outstanding','source_url':'https://example.org/filing','source_document':'issuer filing','period_specific_verified':'true','verification_status':'parsed'}
    assert not normalize(row,companies,'share')['period_specific_verified']
    with pytest.raises(ValueError):normalize({**row,'type':'weighted_average'},companies,'share')
    a=normalize({**row,'verification_status':'independently_verified'},companies,'share')
    assert a['period_specific_verified']


def test_price_conflict_preserves_prior():
    older={'company':'arcelormittal','date':'2025-09-01','close':15.0,'price_type':'raw_unadjusted_eod'}
    changed={**older,'close':17.0}
    out,n,conflicts=ingest([older],[changed],('company','date','price_type'))
    assert out==[older] and n==0 and len(conflicts)==1


def test_official_discovery_separate_from_archive():
    html='''<a href="/reports/2025-report.pdf">Annual Report 2025</a>
    <a href="/reports/2027-report.pdf">Annual Report 2027</a>
    <a href="/other.pdf">Not a report 2025</a>'''
    rows=discover_from_html(html,'https://issuer.example.org/investors','arcelormittal',today=date(2026,12,17))
    assert len(rows)==1 and rows[0]['source_url']=='https://issuer.example.org/reports/2025-report.pdf'
    assert rows[0]['download_status']=='discovered_unreviewed' and rows[0]['verification_status']=='discovered'


def test_pipeline_error_transparency(monkeypatch):
    import scripts.assert_pipeline_health as h
    monkeypatch.setattr(h,'load',lambda n,default=None:{'tasks':{'prices':{'status':'partial_error'},'fx_ecb':{'status':'no_new_data'}}})
    assert check('prices')==['prices: partial_error']
    assert check('fx_ecb')==[]
    assert check('unknown')==['unknown: not run']
