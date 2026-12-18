"""Yahoo chart JSON close prices (daily EOD), rate-limited public source, no guesses.

Optional network ingestion; do not report success when endpoint fails/empty.
"""
import logging, sys, time
from datetime import datetime, timezone
from pathlib import Path
import requests
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import load, save, setup_logging, report_attempt
from import_prices import run as import_offline

def get_chart(session, ticker):
    """Try Yahoo's public chart hosts independently; never synthesize prices."""
    problems=[]
    for host in ('query1.finance.yahoo.com','query2.finance.yahoo.com'):
        url=f'https://{host}/v8/finance/chart/{ticker}'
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
    quotes=(item.get('indicators',{}).get('quote') or [{}])[0]
    closes=quotes.get('close') or []
    if len(ts)!=len(closes):raise ValueError('Mismatched timestamps and prices')
    currency=item.get('meta',{}).get('currency')
    return [dict(company=None, date=datetime.fromtimestamp(t,timezone.utc).date().isoformat(),
                 close=float(p),currency=currency,price_type='raw_unadjusted_eod',source_url=r.url,
                 source_type='third_party_yahoo_chart',verification_status='parsed', retrieved_at=datetime.now(timezone.utc).isoformat())
            for t,p in zip(ts,closes) if p is not None and p>0]

def run():
    offline_ok=import_offline()
    setup_logging('prices');src=load('prices.json',{'records':[],'shares_outstanding':[]});errors=[];processed=0;added=0
    records={(r['company'],r['date']):r for r in src.get('records',[])}
    session=requests.Session()
    for company in load('companies.json',[]):
        try:
            rows=get_chart(session,company['yahoo_ticker']);processed+=1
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
