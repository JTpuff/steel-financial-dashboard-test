"""Offline deterministic fixtures for external-source failure and response contracts."""
import sys
from pathlib import Path
from datetime import date
import requests
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.update_prices import get_eastmoney, get_stooq, get_prices_with_fallback
from scripts.update_fx_ecb import fetch_official_ecb, parse_static_ecb_csv, API, ECB_STATIC
from scripts.download_reports import same_period_official_link
from scripts.update_reports_sec import historic_submission_files, extract_older
from scripts import update_fx_ecb as ecb_job
from scripts import update_prices as prices_job

class Response:
    def __init__(self, status=200, text='', payload=None, url='https://example.com/api'):
        self.status_code=status; self.text=text; self.payload=payload or {}; self.url=url
    def raise_for_status(self):
        if self.status_code >= 400:raise requests.HTTPError(f'{self.status_code} Forbidden')
    def json(self):return self.payload

class Session:
    def __init__(self, responses):self.responses=responses; self.urls=[]
    def get(self, url, **kw):
        self.urls.append(url)
        return self.responses.pop(0)

def test_eastmoney_unadjusted_daily_quotes_from_matching_listing():
    c={'market':'SSE','ticker':'600019','id':'baosteel','trade_currency':'CNY','yahoo_ticker':'600019.SS'}
    client=Session([Response(payload={'rc':0,'data':{'code':'600019','klines':['2025-09-01,1.1,6.12,6.3,5.9','2025-09-02,1.1,6.34']}})])
    rows=get_eastmoney(client,c)
    assert [r['close'] for r in rows]==[6.12,6.34]
    assert all(r['currency']=='CNY' and r['price_type']=='raw_unadjusted_eod' for r in rows)
    assert 'push2his.eastmoney.com' in client.urls[0]

def test_eastmoney_rejects_wrong_security_code():
    c={'market':'SZSE','ticker':'000932','id':'valin','trade_currency':'CNY'}
    with pytest.raises(ValueError, match='security mismatch'):
        get_eastmoney(Session([Response(payload={'rc':0,'data':{'code':'000933','klines':['2025-09-01,1.0,3.5']}})]),c)

def test_yahoo_403_switches_to_independent_eastmoney():
    c={'market':'SSE','ticker':'600019','id':'baosteel','trade_currency':'CNY','yahoo_ticker':'600019.SS'}
    session=Session([Response(403),Response(403),Response(payload={'rc':0,'data':{'code':'600019','klines':['2025-09-01,1,6.12']}})])
    rows=get_prices_with_fallback(session,c)
    assert len(rows)==1 and rows[0]['source_type'].endswith('eastmoney_unadjusted_kline')
    assert len(session.urls)==3

def test_yahoo_403_switches_to_stooq_for_us_listing():
    c={'market':'NYSE','ticker':'MT','id':'arcelormittal','trade_currency':'USD','yahoo_ticker':'MT'}
    client=Session([Response(403),Response(403),Response(text='Date,Open,High,Low,Close,Volume\n2025-09-01,11,12,10,11.9,123\n')])
    result=get_prices_with_fallback(client,c)
    assert result[0]['close']==11.9 and result[0]['currency']=='USD'
    assert result[0]['price_type']=='vendor_eod_adjustment_unspecified'
    assert len(client.urls)==3

def test_ecb_static_csv_fallback_after_combined_404():
    client=Session([Response(404),Response(text='Date, USD, CNY, HKD\n2025-09-02,1.10,7.70,8.58\n2025-09-01,1.12,7.72,8.59\n')])
    rows=fetch_official_ecb(client)
    assert len(rows)==2 and rows[-1]['cny_per_usd']==pytest.approx(7)
    assert rows[-1]['cny_per_hkd']==pytest.approx(7.7/8.58)
    assert client.urls==[API,ECB_STATIC[0]]

def test_ecb_static_csv_rejects_missing_currency_and_future_rows():
    with pytest.raises(ValueError,match='missing'):
        parse_static_ecb_csv('Date,USD\n2025-01-01,1.1\n')
    with pytest.raises(ValueError,match='No same-date'):
        parse_static_ecb_csv('Date,USD,CNY\n2028-01-01,1.1,7.7\n',date(2026,12,18))

def test_report_fallback_official_same_period_without_pdf_claim():
    manifest={('arcelormittal','2025A','https://www.sec.gov/Archives/edgar/data/1243429/123/filing-index.htm'):
      {'company':'arcelormittal','period':'2025A','type':'html',
       'source_url':'https://www.sec.gov/Archives/edgar/data/1243429/123/filing-index.htm',
       'source_type':'SEC_submissions_discovery','verification_status':'parsed',
       'download_status':'linked_html','disclosure_date':'2026-03-06'}}
    row=same_period_official_link('arcelormittal','2025A',manifest)
    assert row['type']=='html' and row['download_status']=='linked_html'
    assert same_period_official_link('arcelormittal','2024A',manifest) is None


def test_sec_old_submissions_pagination_and_issuer_identity():
    wrapper={'filings':{'files':[{'name':'CIK0001243429-submissions-001.json'},
                                  {'name':'outside.json'},
                                  {'name':'CIK0001243429-submissions-002.json'}]}}
    assert historic_submission_files(wrapper)==['CIK0001243429-submissions-001.json',
                                                'CIK0001243429-submissions-002.json']
    historic={'form':['20-F'],'accessionNumber':['0001243429-16-000111'],
              'filingDate':['2016-03-01'],'reportDate':['2015-12-31'],
              'primaryDocument':['20f.htm']}
    found=extract_older(historic,date(2026,12,18))
    assert len(found)==1 and found[0]['period']=='2015A'


def test_fx_update_pipeline_persists_official_static_fallback(monkeypatch):
    state={'fx_history.json':{'records':[]},'fx.json':{'source_type':None,'cny_per_usd':None}}
    written={}
    monkeypatch.setattr(ecb_job,'load',lambda name,default=None:state.get(name,default))
    monkeypatch.setattr(ecb_job,'save',lambda name,obj:written.setdefault(name,obj) or True)
    monkeypatch.setattr(ecb_job,'report_attempt',lambda *args:None)
    monkeypatch.setattr(ecb_job,'setup_logging',lambda *args:None)
    client=Session([Response(404),Response(text='Date,USD,CNY,HKD\n2025-09-02,1.1,7.7,8.58\n')])
    assert ecb_job.run(client)
    assert written['fx_history.json']['records'][0]['cny_per_usd']==pytest.approx(7)
    assert written['fx.json']['source_type']=='official_ECB_EUR_cross_not_CFETS_parity'


def test_price_update_retains_history_when_all_sources_blocked(monkeypatch):
    stored={'schema_version':'4.0','records':[{'company':'arcelormittal','date':'2025-09-01',
             'close':11.9,'currency':'USD','price_type':'raw_unadjusted_eod'}],
            'shares_outstanding':[]}
    changed=[];status=[]
    monkeypatch.setattr(prices_job,'import_offline',lambda:True)
    monkeypatch.setattr(prices_job,'load',lambda name,default=None:stored if name=='prices.json' else
                        [{'id':'arcelormittal','ticker':'MT','yahoo_ticker':'MT','trade_currency':'USD',
                          'market':'NYSE'}])
    monkeypatch.setattr(prices_job,'save',lambda name,rows:changed.append((name,rows)))
    monkeypatch.setattr(prices_job,'setup_logging',lambda *args:None)
    monkeypatch.setattr(prices_job,'report_attempt',lambda *args:status.append(args))
    monkeypatch.setattr(prices_job.time,'sleep',lambda _:None)
    monkeypatch.setattr(prices_job,'get_prices_with_fallback',lambda client,company:
                        (_ for _ in ()).throw(ValueError('all providers returned 403')))
    assert not prices_job.run()
    assert not changed and stored['records'][0]['close']==11.9
    assert status[0][0]=='prices' and status[0][2]==0 and status[0][3]
