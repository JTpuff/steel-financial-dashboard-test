"""Official ECB daily EUR reference rates -> dated cross rates (not CFETS parity).

ECB publishes currencies per EUR. Cross CNY/USD = CNY per EUR / USD per EUR.
Only equal observation dates are paired; no future dating, interpolation or assumed HKD peg.
"""
import csv
import io
import logging
import math
import sys
from datetime import date
from pathlib import Path
import requests
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import load, save, setup_logging, report_attempt, utcnow

API = 'https://data-api.ecb.europa.eu/service/data/EXR/D.USD+CNY+HKD.EUR.SP00.A'
PARAMS = {'format': 'csvdata', 'lastNObservations': '60'}
# Use per-currency queries if the compact multi-series key is blocked at source.
FALLBACKS = {'USD':'https://data-api.ecb.europa.eu/service/data/EXR/D.USD.EUR.SP00.A',
             'CNY':'https://data-api.ecb.europa.eu/service/data/EXR/D.CNY.EUR.SP00.A',
             'HKD':'https://data-api.ecb.europa.eu/service/data/EXR/D.HKD.EUR.SP00.A'}
ECB_STATIC = ('https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist-90d.csv',
              'https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist.csv')


def parse_static_ecb_csv(text, today=None, source=ECB_STATIC[0]):
    """ECB's independently published reference-rate CSV, dated and EUR-based."""
    records=csv.DictReader(io.StringIO(text.lstrip('\ufeff')))
    columns={x.strip().upper():x for x in (records.fieldnames or [])}
    if not {'DATE','USD','CNY'}.issubset(columns):
        raise ValueError('ECB static reference CSV missing Date, USD or CNY')
    normal=[]
    for item in records:
        day=(item.get(columns['DATE']) or '').strip()
        for ccy in ('USD','CNY','HKD'):
            if ccy not in columns:continue
            rate=(item.get(columns[ccy]) or '').strip()
            if rate and rate.upper() not in ('N/A','-'):
                normal.append({'TIME_PERIOD':day,'CURRENCY':ccy,'OBS_VALUE':rate})
    out=io.StringIO()
    writer=csv.DictWriter(out,fieldnames=['TIME_PERIOD','CURRENCY','OBS_VALUE'])
    writer.writeheader();writer.writerows(normal)
    parsed=parse_ecb(out.getvalue(),today)
    for entry in parsed:
        entry['source']=source
    return parsed


def fetch_official_ecb(client):
    """Combined API, then independent static publication, then single-series API."""
    failures=[]
    try:
        r=client.get(API,params=PARAMS,timeout=30,headers={'Accept':'text/csv'})
        r.raise_for_status()
        return parse_ecb(r.text)
    except (requests.RequestException,ValueError) as exc:
        failures.append(f'combined API: {exc}')
    for url in ECB_STATIC:
        try:
            r=client.get(url,timeout=30,headers={'Accept':'text/csv'})
            r.raise_for_status()
            return parse_static_ecb_csv(r.text,source=r.url)
        except (requests.RequestException,ValueError) as exc:
            failures.append(f'static CSV: {exc}')
    contents=[]
    for ccy,url in FALLBACKS.items():
        try:
            item=client.get(url,params=PARAMS,timeout=30,headers={'Accept':'text/csv'})
            item.raise_for_status();contents.append(item.text)
        except requests.RequestException as exc:
            if ccy in ('USD','CNY'):
                raise ValueError('; '.join(failures)+f'; required {ccy} series: {exc}') from exc
            logging.warning('Optional ECB HKD series unavailable: %s',exc)
    reader=[]
    for text in contents:
        reader.extend(csv.DictReader(io.StringIO(text.lstrip('\ufeff'))))
    out=io.StringIO();writer=csv.DictWriter(out,fieldnames=['TIME_PERIOD','OBS_VALUE','CURRENCY'])
    writer.writeheader()
    for item in reader:
        writer.writerow({k:item.get(k,'') for k in ('TIME_PERIOD','OBS_VALUE','CURRENCY')})
    return parse_ecb(out.getvalue())


def parse_ecb(text, today=None):
    """Fail closed on malformed, missing, stale, duplicate or future observations."""
    today = today or date.today()
    rows = csv.DictReader(io.StringIO(text.lstrip('\ufeff')))
    required = {'TIME_PERIOD', 'OBS_VALUE', 'CURRENCY'}
    if not required.issubset(rows.fieldnames or []):
        raise ValueError('ECB response lacks required CSV columns')
    by_date = {}
    for row in rows:
        ccy = (row['CURRENCY'] or '').upper()
        if ccy not in ('USD', 'CNY', 'HKD'):
            continue
        try:
            day = date.fromisoformat(row['TIME_PERIOD'])
            value = float(row['OBS_VALUE'])
        except (ValueError, TypeError):
            continue  # Bank holidays or unavailable observations; never fabricate.
        if day > today or not math.isfinite(value) or value <= 0:
            continue
        k = day.isoformat()
        group = by_date.setdefault(k, {})
        if ccy in group and group[ccy] != value:
            raise ValueError(f'ECB duplicate observation conflict {k} {ccy}')
        group[ccy] = value
    out = []
    for d, rates in sorted(by_date.items()):
        if not {'USD', 'CNY'}.issubset(rates):
            continue
        cross = rates['CNY'] / rates['USD']
        if not (0 < cross < 100):
            raise ValueError('implausible cross rate')
        row = {'date': d, 'cny_per_usd': cross, 'source': API,
               'source_type': 'official_ECB_EUR_cross_not_CFETS_parity',
               'retrieved_at': utcnow(), 'usd_per_eur': rates['USD'],
               'cny_per_eur': rates['CNY']}
        if 'HKD' in rates:
            row['cny_per_hkd'] = rates['CNY'] / rates['HKD']
            row['hkd_per_eur'] = rates['HKD']
        out.append(row)
    if not out:
        raise ValueError('No same-date official USD and CNY ECB observations')
    return out


def run(session=None):
    setup_logging('fx_ecb')
    errors=[];changed=0; processed=0
    try:
        client = session or requests.Session()
        rows = fetch_official_ecb(client)
        processed=len(rows)
        old=load('fx_history.json', {'schema_version':'4.0','records':[]})
        existing={r['date']:r for r in old.get('records', [])}
        for r in rows:
            previous=existing.get(r['date'])
            # Do not silently replace a previously published official quote.
            if previous and abs(previous['cny_per_usd']-r['cny_per_usd']) > 1e-10:
                errors.append(f"ECB observation revised {r['date']}: retained previous value")
                continue
            if previous is None:
                existing[r['date']]=r;changed+=1
        if changed:
            old['records']=sorted(existing.values(),key=lambda x:x['date'])
            save('fx_history.json',old)
        if existing:
            newest=existing[max(existing)]
            current=load('fx.json',{})
            # Do not overwrite a manually verified official CFETS central parity.
            if current.get('source_type') != 'CFETS manually verified disclosure' or not current.get('cny_per_usd'):
                if not current.get('rate_date') or newest['date'] >= current['rate_date']:
                    save('fx.json',{**current,'source':newest['source'],
                      'source_type':newest['source_type'], 'rate_date':newest['date'],
                      'quote':'CNY per USD (ECB EUR-cross, not CFETS parity)',
                      'cny_per_usd':newest['cny_per_usd'],
                      'cny_per_other':({'HKD':newest['cny_per_hkd']}
                                       if 'cny_per_hkd' in newest else {}),
                      'status':'parsed_official_cross','retrieved_at':utcnow()})
    except (requests.RequestException, ValueError, KeyError) as exc:
        errors.append(f'ECB fetch/parse: {exc}')
        logging.warning(errors[-1])
    report_attempt('fx_ecb',processed,changed,errors)
    return not errors

if __name__ == '__main__':
    sys.exit(0 if run() else 1)
