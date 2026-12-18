"""Archive vetted PDFs, fall back to same-period official SEC/issuer document links.

403s must never be bypassed; a verified HTML filing link is useful as a report
reference but is NEVER mislabelled as a downloaded PDF.
"""
import hashlib,sys,logging,requests
from urllib.parse import urlparse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import ROOT,load,save,setup_logging,report_attempt,utcnow


def same_period_official_link(company, period, index):
    """Fallback only to an already enumerated, dated issuer/regulator report."""
    candidates=[r for r in index.values()
                if r.get('company')==company and r.get('period')==period
                and r.get('type')=='html' and r.get('verification_status') in ('parsed','validated','independently_verified')
                and r.get('source_type') in ('SEC_submissions_discovery','issuer_website','official_regulator')
                and str(r.get('source_url','')).startswith('https://')]
    return sorted(candidates,key=lambda r:(r.get('disclosure_date') or '',r['source_url']),reverse=True)[0] if candidates else None

def validate_pdf(blob):
    """Verify signature, trailer and xref/reader integrity; no fabricated archive."""
    if not (len(blob)>1024 and blob.startswith(b'%PDF-') and b'%%EOF' in blob[-8192:]):
        return False
    try:
        from pypdf import PdfReader
        from io import BytesIO
        reader=PdfReader(BytesIO(blob), strict=True)
        return len(reader.pages)>0
    except Exception:
        return False

def run():
    setup_logging('reports');source=load('report_candidates.json',{'records':[]})['records'];old=load('reports_index.json',{'records':[]});index={(r['company'],r['period'],r['source_url']):r for r in old['records']};errs=[];new=0
    for c in source:
        key=None
        try:
            needed=['company','period','type','source_url','disclosure_date','version']
            if any(not c.get(k) for k in needed):raise ValueError('incomplete verified candidate')
            url=c['source_url'];p=urlparse(url)
            if p.scheme!='https' or not p.netloc:raise ValueError('invalid https URL')
            if c['company'] not in {r['id'] for r in load('companies.json')}:raise ValueError('unknown company')
            key=(c['company'],c['period'],url)
            damaged_prior_archive=False
            if key in index and index[key].get('download_status')=='downloaded':
                archived=index[key].get('archive_path')
                f=ROOT/archived if archived else None
                if f and f.is_file() and validate_pdf(f.read_bytes()) and hashlib.sha256(f.read_bytes()).hexdigest()==index[key].get('sha256'):
                    continue
                damaged_prior_archive=True
                logging.warning('Archived PDF missing/corrupt: %s; reattempting source',key)
            if c['type']=='html':
                index[key]={**c,'download_status':'linked_html','archived_at':utcnow()};new+=1;continue
            if c['type']!='pdf':raise ValueError('unsupported document type')
            if not c.get('disclosure_date') or c.get('verification_status') not in ('parsed','validated','independently_verified'):
                raise ValueError('candidate must have a reviewed disclosure date and link')
            r=requests.get(url,timeout=30,headers={'User-Agent':'Mozilla/5.0 (SteelDashboard report archive)'},allow_redirects=True,stream=True)
            r.raise_for_status()
            if urlparse(r.url).scheme!='https':raise ValueError('redirected to non-HTTPS URL')
            chunks=[];size=0
            for chunk in r.iter_content(chunk_size=131072):
                size+=len(chunk)
                if size>35*1024*1024:raise ValueError('PDF exceeds per-document archival size cap')
                chunks.append(chunk)
            blob=b''.join(chunks)
            if not validate_pdf(blob):raise ValueError('Invalid / truncated PDF')
            digest=hashlib.sha256(blob).hexdigest()
            folder=ROOT/'reports'/c['company'];folder.mkdir(parents=True,exist_ok=True)
            target=folder/f'{digest}.pdf'
            if not target.exists():target.write_bytes(blob)
            index[key]={**c,'download_status':'downloaded','archive_path':f'reports/{c["company"]}/{digest}.pdf','sha256':digest,'file_size':len(blob),'archived_at':utcnow()};new+=1
        except (ValueError,KeyError,requests.RequestException) as e:
            errs.append(f"{c.get('company','unknown')} {c.get('period','?')}: {e}")
            logging.warning(errs[-1])
            if isinstance(key,tuple):
                previous=index.get(key)
                if previous and previous.get('download_status') in ('downloaded','linked_html') and not (previous.get('download_status')=='downloaded' and not (ROOT/str(previous.get('archive_path') or '__missing__')).is_file()):
                    continue
                fallback=same_period_official_link(c['company'],c['period'],index)
                index[key]={**c,'download_status':'linked_pdf_not_archived','error':str(e),
                            'last_attempt':utcnow(), 'archive_path':None,
                            'fallback_report_url':fallback['source_url'] if fallback else None,
                            'fallback_report_type':'linked_html_not_pdf' if fallback else None}
            # Preserve the externally published URL and report failed local archive.
    if new or errs:
        old['records']=list(index.values());save('reports_index.json',old)
    report_attempt('reports',len(source),new,errs)
    return not errs
if __name__=='__main__':sys.exit(0 if run() else 1)
