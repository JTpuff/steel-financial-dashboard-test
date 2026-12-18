"""Import issuer/exchange-sourced historical prices and dated share counts from CSV.

This offline path is intentionally independent of blocked/unstable Yahoo endpoints.
Only explicit sourced observations are ingested. Conflicts preserve prior values.
"""
import csv
import logging
import math
import sys
from datetime import date
from pathlib import Path
from urllib.parse import urlparse
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, load, save, setup_logging, report_attempt, utcnow

PRICE_FIELDS={'company','date','close','currency','market','price_type','source_url'}
SHARE_FIELDS={'company','date','count','currency','market','type','source_url','source_document'}
PRICE_TYPES={'raw_unadjusted_eod','adjusted_eod'}

def read_csv(path, required):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        rows=csv.DictReader(stream)
        if not required.issubset(rows.fieldnames or []):
            raise ValueError(f'{path.name}: missing {sorted(required-set(rows.fieldnames or []))}')
        yield from rows

def normalize(row, companies, kind, today=None):
    today=today or date.today()
    c=companies.get(row.get('company'))
    if not c: raise ValueError('unknown company')
    d=date.fromisoformat(row['date'])
    if d>today or d.year<2000:raise ValueError('future or out-of-range date')
    url=row['source_url'];p=urlparse(url)
    if p.scheme!='https' or not p.netloc:raise ValueError('non-HTTPS source URL')
    if row['currency']!=c['trade_currency'] or row['market']!=c['market']:
        raise ValueError('listing currency/market mismatch')
    result=dict(row)
    if kind=='price':
        if row['price_type'] not in PRICE_TYPES:raise ValueError('unknown adjustment basis')
        val=float(row['close'])
        if not math.isfinite(val) or val<=0:raise ValueError('invalid close')
        result['close']=val
        result['source_type']='exchange_or_issuer_csv';result['verification_status']='parsed'
    else:
        if row['type']!='issued_outstanding':raise ValueError('weighted-average EPS shares are not accepted')
        val=float(row['count'])
        if not math.isfinite(val) or val<=0 or not row['source_document']:raise ValueError('invalid share evidence')
        result['count']=val
        # Never infer period-specific share counts from historic trading prices.
        result['period_specific_verified']=row.get('period_specific_verified','').lower()=='true' and row.get('verification_status')=='independently_verified'
        result['verification_status']=row.get('verification_status') or 'parsed'
        result['source_type']='issuer_share_count_csv'
    result['retrieved_at']=utcnow()
    return result

def ingest(existing, incoming, fields):
    index={tuple(r.get(k) for k in fields):r for r in existing}
    conflicts=[];added=0
    for r in incoming:
        k=tuple(r.get(f) for f in fields)
        if k in index:
            old=index[k]
            value_field='close' if 'close' in r else 'count'
            if old.get(value_field)!=r[value_field]: conflicts.append(str(k))
            continue
        index[k]=r;added+=1
    return sorted(index.values(),key=lambda x:(x['company'],x['date'])),added,conflicts

def run():
    setup_logging('import_prices')
    companies={c['id']:c for c in load('companies.json')}
    data=load('prices.json',{'schema_version':'4.0','records':[],'shares_outstanding':[]})
    errors=[];counts=0;added=0
    for sub,key,kind,required,identity in [
        ('prices','records','price',PRICE_FIELDS,('company','date','price_type')),
        ('shares','shares_outstanding','share',SHARE_FIELDS,('company','date','market','type'))]:
        incoming=[]
        for file in sorted((ROOT/'imports'/sub).glob('*.csv')):
            try:
                for i,row in enumerate(read_csv(file,required),2):
                    counts+=1
                    try:incoming.append(normalize(row,companies,kind))
                    except (ValueError,KeyError,TypeError) as exc:errors.append(f'{file.name}:{i} {exc}')
            except (OSError,ValueError) as exc:errors.append(str(exc))
        merged,n,conflicts=ingest(data.get(key,[]),incoming,identity)
        errors.extend(f'{kind} conflicting observation retained: {c}' for c in conflicts)
        if n:data[key]=merged;added+=n
    if added:save('prices.json',data)
    report_attempt('import_prices',counts,added,errors)
    return not errors

if __name__=='__main__':sys.exit(0 if run() else 1)
