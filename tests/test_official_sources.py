"""Contract tests with *synthetic fixtures*; never ship these as financial data."""
import sys
from pathlib import Path
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.update_fx_ecb import parse_ecb
from scripts.update_sec_financials import extract as extract_facts
from scripts.update_reports_sec import extract as extract_reports
from scripts.common import upsert_existing
from datetime import date


def test_ecb_same_date_cross_and_missing_hkd():
    text='TIME_PERIOD,CURRENCY,OBS_VALUE\n2025-06-02,USD,1.1\n2025-06-02,CNY,7.7\n2025-06-02,HKD,8.58\n2025-06-03,USD,1.2\n'
    rows=parse_ecb(text,date(2025,6,30))
    assert len(rows)==1
    assert rows[0]['cny_per_usd']==pytest.approx(7)
    assert rows[0]['cny_per_hkd']==pytest.approx(7.7/8.58)
    assert rows[0]['source_type']=='official_ECB_EUR_cross_not_CFETS_parity'

def test_ecb_reject_malformed_future_and_duplicates():
    with pytest.raises(ValueError):parse_ecb('date,rate\n2025-01-01,7')
    with pytest.raises(ValueError):parse_ecb('TIME_PERIOD,CURRENCY,OBS_VALUE\n2027-01-01,USD,1.1\n2027-01-01,CNY,7.7\n',date(2026,12,17))
    with pytest.raises(ValueError):parse_ecb('TIME_PERIOD,CURRENCY,OBS_VALUE\n2025-01-01,USD,1.1\n2025-01-01,USD,1.2\n2025-01-01,CNY,7.7\n',date(2025,1,1))

def test_sec_xbrl_source_filters_and_unit_conservation():
    p={'entityName':'ArcelorMittal S.A.','cik':1243429,
       'facts':{'ifrs-full':{'Revenue':{'units':{'USD':[
           {'fy':2024,'fp':'FY','form':'20-F','start':'2024-01-01','end':'2024-12-31','filed':'2025-02-20','accn':'0001243429-25-000012','val':1000000000},
           {'fy':2024,'fp':'FY','form':'6-K','start':'2024-01-01','end':'2024-12-31','filed':'2025-02-15','accn':'0001243429-25-000011','val':555555},
           {'fy':2027,'fp':'FY','form':'20-F','start':'2027-01-01','end':'2027-12-31','filed':'2028-01-01','accn':'0001243429-28-000001','val':999999},
       ]}}}}}
    out=extract_facts(p,date(2026,12,17))
    assert len(out)==1 and out[0]['value']==1000 and out[0]['unit']=='USD million'
    assert out[0]['verification_status']=='parsed' and out[0]['period']=='2024A'
    assert out[0]['source_url'].startswith('https://www.sec.gov/Archives/edgar/')
    with pytest.raises(ValueError):extract_facts({**p,'entityName':'Unrelated Corp'})

def test_sec_report_submissions_link_not_fabricated_pdf():
    p={'name':'ArcelorMittal S.A.','cik':1243429,'filings':{'recent':{
       'form':['20-F','6-K','20-F/A'],
       'accessionNumber':['0001243429-25-000012','0001243429-25-000013','0001243429-27-000014'],
       'filingDate':['2025-02-20','2025-04-12','2027-01-02'],
       'reportDate':['2024-12-31','2025-03-31','2025-12-31'],
       'primaryDocument':['form20f.htm','q.htm','amend.htm']}}}
    out=extract_reports(p,date(2026,12,17))
    assert len(out)==1 and out[0]['type']=='html' and out[0]['period']=='2024A'
    assert 'index.htm' in out[0]['source_url'] and out[0]['verification_status']=='parsed'
    with pytest.raises(ValueError):extract_reports({**p,'cik':12345})

def test_preserve_previous_verified_record_and_same_date_conflict():
    key=('company','metric','period')
    old={'company':'a','metric':'revenue','period':'2025A','value':100,
         'verification_status':'independently_verified','disclosure_date':'2026-02-01'}
    new={**old,'value':0,'verification_status':'parsed','disclosure_date':'2026-03-01'}
    assert upsert_existing([old],[new],key)==([old],0)
    same={**old,'value':101,'disclosure_date':'2026-02-01'}
    assert upsert_existing([old],[same],key)==([old],0)
    newer={**old,'value':101,'disclosure_date':'2026-03-01'}
    assert upsert_existing([old],[newer],key)[1]==1
