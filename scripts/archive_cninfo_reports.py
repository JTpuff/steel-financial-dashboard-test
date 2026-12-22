"""Download genuine CNINFO annual-report PDFs into a *review queue*, never a verified fact table.

Archived documents have content hashes and remain 'discovered' until independently
reviewed. Use --company and --year to target a small, auditable batch. Requires
CNINFO links previously retrieved in data/discovered_reports.json.
"""
import argparse
import hashlib
import json
import logging
import sys
from pathlib import Path
from urllib.parse import urlparse
import requests
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import ROOT, load, save, report_attempt, setup_logging, utcnow
from download_reports import validate_pdf
from discover_cninfo_annual import DOCUMENT_HOST, HEADERS

MAX_SIZE = 30 * 1024 * 1024


def trusted_link(item):
    """Trust only metadata from our official CNINFO discovery adapter."""
    p = urlparse(str(item.get('source_url') or ''))
    return (item.get('source_type') == 'CNINFO_issuer_announcement_discovery'
            and item.get('verification_status') == 'discovered'
            and item.get('download_status') in ('discovered_unreviewed','downloaded_unreviewed')
            and item.get('document_type') == 'annual_report'
            and item.get('type') == 'pdf'
            and item.get('period', '').endswith('A')
            and p.scheme == 'https' and p.hostname == DOCUMENT_HOST
            and p.path.startswith('/finalpage/') and p.path.lower().endswith('.pdf')
            and not p.query and not p.fragment and '..' not in p.path.split('/'))


def fetch_pdf(session, url):
    response = session.get(url, headers=HEADERS, timeout=55, stream=True, allow_redirects=True)
    response.raise_for_status()
    dest = urlparse(response.url)
    if dest.scheme != 'https' or dest.hostname != DOCUMENT_HOST:
        raise ValueError('off-domain PDF redirect refused')
    pieces, n = [], 0
    for chunk in response.iter_content(chunk_size=131072):
        n += len(chunk)
        if n > MAX_SIZE:
            raise ValueError('PDF exceeds 30 MiB safety cap')
        pieces.append(chunk)
    data = b''.join(pieces)
    if not validate_pdf(data):
        raise ValueError('PDF is missing, truncated or fails structural integrity check')
    return data


def run(company=None, year=None, maximum=4, session=None):
    setup_logging('cninfo_archive')
    if maximum < 1 or maximum > 30:
        raise ValueError('maximum must be between 1 and 30')
    target = json.loads((ROOT / 'config' / 'v4_target_companies.json').read_text(encoding='utf-8'))
    known = {c['id'] for c in target if c.get('market') in ('SSE', 'SZSE')}
    if company and company not in known:
        raise ValueError('unknown SSE/SZSE company ID')
    if year and not 2006 <= year <= 2025:
        raise ValueError('year must be between 2006 and 2025')
    data = load('discovered_reports.json', {'records': []})
    records = data.get('records', [])
    selected = sorted((r for r in records if trusted_link(r)
                       and r.get('company') in known
                       and (not company or r['company'] == company)
                       and (not year or r['period'] == f'{year}A')),
                      key=lambda r: (r['company'], r['period'], r['source_url']))
    # Deduplicate by company & period. Do not silently choose among revisions:
    # latest disclosure date is preferred but evidence remains 'unreviewed'.
    by_year = {}
    for r in selected:
        key = (r['company'], r['period'])
        if key not in by_year or (r.get('disclosure_date', ''), r['source_url']) > (
                by_year[key].get('disclosure_date', ''), by_year[key]['source_url']):
            by_year[key] = r
    chosen = list(by_year.values())[:maximum]
    client = session or requests.Session()
    errors, processed, changed = [], 0, 0
    if not chosen:
        errors.append('No eligible previously discovered CNINFO annual PDF for the selected company/year; run discovery first')
    for r in chosen:
        try:
            current = r.get('archive_path')
            if current and r.get('sha256'):
                file = ROOT / current
                if file.is_file() and hashlib.sha256(file.read_bytes()).hexdigest() == r['sha256']:
                    continue
            processed += 1
            blob = fetch_pdf(client, r['source_url'])
            digest = hashlib.sha256(blob).hexdigest()
            target = ROOT / 'reports' / r['company'] / (digest + '.pdf')
            target.parent.mkdir(parents=True, exist_ok=True)
            if not target.exists():
                target.write_bytes(blob)
            r.update(archive_path=str(target.relative_to(ROOT)), sha256=digest,
                     file_size=len(blob), download_status='downloaded_unreviewed',
                     archived_at=utcnow())
            changed += 1
        except (requests.RequestException, ValueError, KeyError, OSError) as exc:
            errors.append(f"{r['company']} {r['period']}: {exc}")
            logging.warning(errors[-1])
    if changed:
        save('discovered_reports.json', data)
    report_attempt('cninfo_archive', processed, changed, errors)
    return not errors


if __name__ == '__main__':
    p = argparse.ArgumentParser(description='Archive selected, still-unreviewed A-share PDFs')
    p.add_argument('--company', default=None, help='Company id from data/companies.json')
    p.add_argument('--year', type=int, default=None)
    p.add_argument('--max-documents', type=int, default=4)
    args = p.parse_args()
    sys.exit(0 if run(args.company, args.year, args.max_documents) else 1)
