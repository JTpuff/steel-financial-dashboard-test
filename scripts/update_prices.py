"""Public EOD price adapters: Yahoo -> exchange-specific independent providers.

No interpolation, proxy tickers, price revisions or unlabelled corporate-action
adjustments. Network access may still fail; in that case retain prior observations.
"""
import csv, io, json, logging, math, sys, time
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import quote
import requests
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import ROOT, load, save, setup_logging, report_attempt
from import_prices import run as import_offline

def get_chart(session, ticker):
    """Try Yahoo's public chart hosts independently; never synthesize prices."""
    problems=[]
    for host in ('query1.finance.yahoo.com','query2.finance.yahoo.com'):
        url=f'https://{host}/v8/finance/chart/{quote(ticker, safe="")}'
        try:
            r=session.get(url,params={'range':'20y','interval':'1d'},timeout=25,
                headers={'User-Agent':'Mozilla/5.0 (compatible; SteelFinancialDashboard/4.0)'})
            r.raise_for_status()
            result=r.json().get('chart',{}).get('result') or []
            if result:break
            problems.append(f'{host}: empty result')
        except (requests.RequestException,ValueError,KeyError) as exc:
            problems.append(f'{host}: {exc}')
    else:raise ValueError('; '.join(problems))
    if not result:raise ValueError(f'No chart result: {ticker}')
    item=result[0]
    ts=item.get('timestamp') or []
    indicators=item.get('indicators',{})
    quotes=(indicators.get('quote') or [{}])[0]
    closes=quotes.get('close') or []
    adjusted=(indicators.get('adjclose') or [{}])[0].get('adjclose') or []
    if adjusted and len(adjusted)!=len(closes):raise ValueError('Mismatched adjusted-close observations')
    if len(ts)!=len(closes):raise ValueError('Mismatched timestamps and prices')
    currency=item.get('meta',{}).get('currency')
    rows=[]
    for i,(t,p) in enumerate(zip(ts,closes)):
        if p is None or p<=0:continue
        observation=dict(company=None,date=datetime.fromtimestamp(t,timezone.utc).date().isoformat(),
            close=float(p),currency=currency,price_type='raw_unadjusted_eod',source_url=r.url,
            source_type='third_party_yahoo_chart',verification_status='parsed',retrieved_at=datetime.now(timezone.utc).isoformat())
        # Retain Yahoo adjusted close separately as metadata, not as raw close.
        if adjusted and adjusted[i] is not None:observation['adjusted_close']=float(adjusted[i])
        rows.append(observation)
    return rows


def _price(day, close, currency, url, provider, adjustment='raw_unadjusted_eod'):
    day=date.fromisoformat(day).isoformat()
    value=float(close)
    if not math.isfinite(value) or value<=0 or day>date.today().isoformat():
        raise ValueError('invalid dated EOD quote')
    return {'company':None,'date':day,'close':value,'currency':currency,
            'price_type':adjustment,'source_url':url,
            'source_type':provider,'verification_status':'parsed',
            'retrieved_at':datetime.now(timezone.utc).isoformat()}


def get_stooq(session, company):
    """Independent public CSV for the US NYSE line; never use as a proxy for A/H lines."""
    if company['id']!='arcelormittal':
        raise ValueError('Stooq adapter not configured for this listing')
    url='https://stooq.com/q/d/l/'
    resp=session.get(url,params={'s':'mt.us','i':'d','d1':'20060101',
                                  'd2':date.today().strftime('%Y%m%d')},timeout=35,
                     headers={'User-Agent':'Mozilla/5.0 (compatible; GlobalSteelDashboard/4.1)'})
    resp.raise_for_status()
    rows=csv.DictReader(io.StringIO(resp.text.lstrip('\ufeff')))
    if not {'Date','Close'}.issubset(rows.fieldnames or []):
        raise ValueError('Stooq CSV unavailable or malformed')
    # Stooq's corporate-action adjustment policy is not guaranteed to match raw
    # exchange closes. Keep it for charting, not raw-price market capitalization.
    output=[_price(r['Date'],r['Close'],company['trade_currency'],resp.url,
                   'third_party_stooq_daily_vendor_basis',
                   'vendor_eod_adjustment_unspecified') for r in rows if r.get('Close')]
    if not output:raise ValueError('Stooq history empty')
    return output


def get_eastmoney(session, company):
    """Eastmoney unadjusted SSE/SZSE daily K lines; validate returned security ID."""
    if company['market'] not in ('SSE','SZSE') or not company['ticker'].isdigit():
        raise ValueError('Eastmoney does not cover this listing')
    secid=('1.' if company['market']=='SSE' else '0.')+company['ticker']
    resp=session.get('https://push2his.eastmoney.com/api/qt/stock/kline/get',
        params={'secid':secid,'klt':'101','fqt':'0','beg':'20060101',
                'end':date.today().strftime('%Y%m%d'),'fields1':'f1,f2,f3,f4,f5,f6',
                'fields2':'f51,f52,f53,f54,f55,f56,f57','lmt':'100000'},
        headers={'User-Agent':'Mozilla/5.0 (compatible; GlobalSteelDashboard/4.1)'},timeout=35)
    resp.raise_for_status()
    payload=resp.json()
    item=payload.get('data') or {}
    if payload.get('rc') != 0 or str(item.get('code')) != company['ticker']:
        raise ValueError('Eastmoney response security mismatch / empty')
    lines=item.get('klines') or []
    output=[]
    for line in lines:
        parts=line.split(',')
        if len(parts)<3:raise ValueError('Malformed Eastmoney K-line')
        # f51=date, f52=open, f53=close, fqt=0 means unadjusted.
        output.append(_price(parts[0],parts[2],company['trade_currency'],resp.url,
                             'third_party_eastmoney_unadjusted_kline'))
    if not output:raise ValueError('Eastmoney history empty')
    return output


def get_prices_with_fallback(session, company):
    failures=[]
    adapters=[('yahoo',lambda:get_chart(session,company['yahoo_ticker']))]
    if company['market'] in ('SSE','SZSE'):
        adapters.append(('eastmoney',lambda:get_eastmoney(session,company)))
    if company['id']=='arcelormittal':
        adapters.append(('stooq',lambda:get_stooq(session,company)))
    for label,fetch in adapters:
        try:
            rows=fetch()
            if not rows:raise ValueError('empty source')
            if any(r['currency']!=company['trade_currency'] for r in rows):
                raise ValueError('listing currency mismatch')
            logging.info('%s prices sourced from %s (%d)',company['id'],label,len(rows))
            return rows
        except (requests.RequestException,ValueError,KeyError,TypeError,IndexError) as exc:
            failures.append(f'{label}: {exc}')
    raise ValueError('; '.join(failures))

def run():
    offline_ok=import_offline()
    setup_logging('prices');src=load('prices.json',{'records':[],'shares_outstanding':[]});errors=[];processed=0;added=0
    records={(r['company'],r['date']):r for r in src.get('records',[])}
    session=requests.Session()
    legacy = {c['id']: c for c in load('companies.json', [])}
    target = json.loads((ROOT / 'config' / 'v4_target_companies.json').read_text(encoding='utf-8'))
    universe = [{**legacy.get(c['id'], {}), **c} for c in target]
    universe_ids = {c['id'] for c in universe}
    for company in universe:
        try:
            rows=get_prices_with_fallback(session,company);processed+=1
            if not rows:raise ValueError('Price source empty')
            # Reject future-dated ticks before updating historical snapshots.
            today=datetime.now(timezone.utc).date().isoformat()
            if any(r['date']>today for r in rows):raise ValueError('future price observation')
            for r in rows:
                r['company']=company['id']
                if r['currency']!=company['trade_currency']:
                    raise ValueError('Trading currency mismatch')
                key=(r['company'],r['date']);prior=records.get(key)
                if prior is None:records[key]=r;added+=1
                elif prior.get('close')!=r['close'] or prior.get('currency')!=r['currency']:
                    logging.warning('Price revision %s %s: retained historical value',r['company'],r['date'])
            logging.info('%s: %d prices fetched',company['id'],len(rows))
        except (requests.RequestException,ValueError,KeyError,TypeError) as exc:
            logging.warning('%s: %s',company['id'],exc);errors.append(f"{company['id']}: {exc}")
        time.sleep(0.15)
    src['records']=sorted(records.values(),key=lambda x:(x['company'],x['date']))
    if added:save('prices.json',src)
    report_attempt('prices',processed,added,errors)
    return not errors and offline_ok
if __name__=='__main__':sys.exit(0 if run() else 1)
