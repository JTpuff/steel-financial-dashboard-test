"""Discover genuine SSE/SZSE annual filing PDFs on CNINFO without publishing unreviewed data.

CNINFO's web AJAX service is not a documented stable API; network access, response
shapes and throttling can change. Only links actually returned by CNINFO are saved.
No earnings numbers are inferred from URLs, titles or scraped search snippets.
"""
from __future__ import annotations
import argparse
import json
import logging
import re
import sys
import time
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import urlparse
import requests
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, load, save, setup_logging, report_attempt, utcnow

ENDPOINT = 'https://www.cninfo.com.cn/new/hisAnnouncement/query'
SEARCH = 'https://www.cninfo.com.cn/new/information/topSearch/query'
LISTS = ('https://www.cninfo.com.cn/new/data/sse_stock.json',
         'https://www.cninfo.com.cn/new/data/szse_stock.json')
DOCUMENT_HOST = 'static.cninfo.com.cn'
# Exclude summaries, forecasts, cancellations, English-only, corrections notices.
NOT_FULL = re.compile(r'摘要|取消|提示性公告|更正公告|补充公告|英文|英文版|问询|回复|审计报告', re.I)
YEAR_IN_TITLE = re.compile(r'(?<!\d)(20(?:0[6-9]|1\d|2[0-5]))\s*年\s*年度报告')
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (compatible; SteelFinancialDashboard/4.2; public disclosure research)',
    'Referer': 'https://www.cninfo.com.cn/',
    'Accept': 'application/json, text/javascript, */*; q=0.01',
}


def exchange(company):
    ticker = str(company.get('ticker', ''))
    market = company.get('market')
    if not re.fullmatch(r'\d{6}', ticker) or market not in ('SSE', 'SZSE'):
        raise ValueError('only six-digit SSE/SZSE A shares are supported')
    if market == 'SSE' and not ticker.startswith('6'):
        raise ValueError('SSE code mismatch')
    if market == 'SZSE' and not ticker.startswith(('0', '3')):
        raise ValueError('SZSE code mismatch')
    return 'sse' if market == 'SSE' else 'szse'


def resolve_org(session, company):
    """Resolve stock's orgId instead of assuming a guessed ID."""
    ticker = company['ticker']
    matches = []
    lookup_urls = [LISTS[0] if company['market'] == 'SSE' else LISTS[1]]
    for url in lookup_urls:
        try:
            response = session.get(url, headers=HEADERS, timeout=25)
            response.raise_for_status()
            payload = response.json()
            items = payload if isinstance(payload, list) else payload.get('stockList', [])
            matches.extend(_org_ids(items, ticker))
        except (requests.RequestException,ValueError,TypeError,KeyError):
            logging.warning('CNINFO issuer list unavailable, trying search endpoint: %s', url)
    if len(set(matches)) != 1:
        response = session.post(SEARCH, data={'keyWord': ticker, 'maxNum': '20'},
                                headers=HEADERS, timeout=25)
        response.raise_for_status()
        payload = response.json()
        items = payload if isinstance(payload, list) else (payload.get('stockList') or payload.get('records') or [])
        matches.extend(_org_ids(items, ticker))
    if len(set(matches)) != 1:
        raise ValueError(f'CNINFO issuer orgId missing/ambiguous for {ticker}; no guess used')
    return matches[0]


def _org_ids(items, ticker):
    if not isinstance(items, list):
        return []
    values=[]
    for obj in items:
        if not isinstance(obj, dict) or str(obj.get('code') or obj.get('secCode') or obj.get('stockCode') or '') != ticker:
            continue
        oid=str(obj.get('orgId') or obj.get('orgid') or obj.get('orgID') or '').strip()
        if re.fullmatch(r'[A-Za-z0-9_-]{5,50}',oid):
            values.append(oid)
    return values


def parse_annual(items, company, today=None):
    today = today or date.today()
    ticker = company['ticker']
    records = []
    if not isinstance(items, list):
        raise ValueError('CNINFO announcements must be an array')
    for item in items:
        if not isinstance(item, dict) or str(item.get('secCode', '')) != ticker:
            continue
        title = re.sub(r'<[^>]+>', '', str(item.get('announcementTitle') or '')).strip()
        if NOT_FULL.search(title):
            continue
        m = YEAR_IN_TITLE.search(title)
        if not m:
            continue
        year = int(m.group(1))
        if not 2006 <= year <= min(2025, today.year):
            continue
        rel = str(item.get('adjunctUrl') or '').lstrip('/')
        parsed = urlparse('https://' + DOCUMENT_HOST + '/' + rel)
        if (not rel.startswith('finalpage/') or not parsed.path.lower().endswith('.pdf')
                or '..' in parsed.path.split('/') or parsed.hostname != DOCUMENT_HOST
                or parsed.query or parsed.fragment or '\\' in rel or '%' in rel):
            continue
        try:
            timestamp = float(item['announcementTime']) / 1000
            disclosed = datetime.fromtimestamp(timestamp, tz=timezone.utc).date()
        except (ValueError, TypeError, KeyError, OverflowError, OSError):
            continue
        if not (date(year, 1, 1) <= disclosed <= today):
            continue
        source = parsed.geturl()
        records.append({
            'company': company['id'], 'period': f'{year}A', 'type': 'pdf',
            'source_url': source, 'disclosure_date': disclosed.isoformat(),
            'version': title, 'source_type': 'CNINFO_issuer_announcement_discovery',
            'document_type': 'annual_report', 'issuer_code': ticker,
            'download_status': 'discovered_unreviewed',
            'verification_status': 'discovered', 'discovered_at': utcnow(),
            'discovered_from': ENDPOINT,
            'link_text': title,
        })
    return records


def pages(session, company, org_id, start_year, end_year, *, page_limit=30):
    column = exchange(company)
    # Small year windows prevent a high-volume issuer from hiding older filings.
    for first in range(start_year, end_year + 1, 4):
        last = min(first + 3, end_year)
        for n in range(1, page_limit + 1):
            form = {'stock': f"{company['ticker']},{org_id}", 'tabName': 'fulltext',
                    'column': column, 'category': 'category_ndbg_szsh;',
                    'seDate': f'{first}-01-01~{last + 1}-12-31',
                    'pageNum': str(n), 'pageSize': '30', 'isHLtitle': 'false'}
            response = session.post(ENDPOINT, data=form, timeout=30, headers=HEADERS)
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, dict) or not isinstance(payload.get('announcements'), list):
                raise ValueError('CNINFO announcement response is missing announcements array')
            found = payload['announcements']
            yield found
            count = payload.get('totalpages')
            if not found or (count is not None and n >= int(count)) or len(found) < 30:
                break
            if n == page_limit:
                raise ValueError(f'CNINFO result pagination exceeded {page_limit} pages in {first}–{last}')
            time.sleep(0.2)
        time.sleep(0.2)


def run(session=None, start_year=2006, end_year=2025):
    setup_logging('cninfo_annual')
    if not (2006 <= start_year <= end_year <= 2025):
        raise ValueError('supported annual periods are 2006–2025')
    client = session or requests.Session()
    # Discover only the requested target universe. The legacy universe remains
    # in data/companies.json and is never deleted or replaced by this job.
    target = json.loads((ROOT / 'config' / 'v4_target_companies.json').read_text(encoding='utf-8'))
    target_by_id = {c['id']: c for c in target}
    legacy = {c['id']: c for c in load('companies.json')}
    companies = [{**legacy.get(c['id'], {}), **c}
                 for c in target if c.get('market') in ('SSE', 'SZSE')]
    data = load('discovered_reports.json', {'schema_version': '4.0', 'records': []})
    existing = {(r.get('company'), r.get('source_url')): r for r in data['records']}
    errors, processed, added = [], 0, 0
    for company in companies:
        try:
            org_id = resolve_org(client, company)
            for block in pages(client, company, org_id, start_year, end_year):
                processed += len(block)
                for entry in parse_annual(block, company):
                    key = (entry['company'], entry['source_url'])
                    if key not in existing:
                        existing[key] = entry
                        added += 1
        except (requests.RequestException, ValueError, TypeError, KeyError) as exc:
            error = f"{company['id']}: {exc}"
            errors.append(error)
            logging.warning(error)
        # Continue after each issuer error; never erase existing observations.
        time.sleep(0.2)
    if added:
        data['records'] = sorted(existing.values(),
                                 key=lambda r: (r['company'], r['period'], r['source_url']))
        save('discovered_reports.json', data)
    if processed == 0 and not errors:
        errors.append('No announcements returned from CNINFO for any SSE/SZSE issuer')
    report_attempt('cninfo_annual', processed, added, errors)
    return not errors


if __name__ == '__main__':
    p = argparse.ArgumentParser(description='Discover unreviewed CNINFO annual PDF links')
    p.add_argument('--start-year', type=int, default=2006)
    p.add_argument('--end-year', type=int, default=2025)
    args = p.parse_args()
    sys.exit(0 if run(start_year=args.start_year, end_year=args.end_year) else 1)
