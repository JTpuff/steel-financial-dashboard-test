"""Discover ArcelorMittal SEC 20-F filing index pages, including older filing pages.

Only published SEC accession numbers are linked; no PDF URLs are guessed.
Always identify the issuer and require form/date/primary-document metadata.
"""
import logging
import os
import re
import sys
from datetime import date
from pathlib import Path
import requests
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import load,save,setup_logging,report_attempt,utcnow
from update_sec_financials import CIK

URL=f'https://data.sec.gov/submissions/CIK{CIK}.json'

def extract(payload, today=None):
    today=today or date.today()
    if str(payload.get('cik','')).zfill(10)!=CIK or 'arcelormittal' not in str(payload.get('name','')).replace(' ','').lower():
        raise ValueError('SEC submissions issuer identity mismatch')
    recent=(payload.get('filings') or {}).get('recent') or {}
    keys=('form','accessionNumber','filingDate','reportDate','primaryDocument')
    if not all(isinstance(recent.get(k),list) for k in keys):
        raise ValueError('SEC submissions filing arrays missing')
    count=len(recent['form'])
    if any(len(recent[k])!=count for k in keys):
        raise ValueError('SEC filings array length mismatch')
    results=[]
    for i,form in enumerate(recent['form']):
        if form not in ('20-F','20-F/A'):continue
        accession=recent['accessionNumber'][i]
        if not re.fullmatch(r'\d{10}-\d{2}-\d{6}',accession):continue
        try:
            filed=date.fromisoformat(recent['filingDate'][i]);report=date.fromisoformat(recent['reportDate'][i])
        except ValueError:continue
        if not (2006<=report.year<=today.year and report<=today and filed<=today):continue
        period=f'{report.year}A'
        url=f'https://www.sec.gov/Archives/edgar/data/{int(CIK)}/{accession.replace("-", "")}/{accession}-index.htm'
        results.append({'company':'arcelormittal','period':period,'type':'html','source_url':url,
                        'disclosure_date':filed.isoformat(),'version':accession,
                        'source_type':'SEC_submissions_discovery','document_type':form,
                        'primary_document':recent['primaryDocument'][i],
                        'download_status':'linked_html','archived_at':utcnow(),
                        'verification_status':'parsed'})
    return results


def historic_submission_files(payload):
    """Older SEC filings are exposed in separate data.sec.gov/submissions files."""
    files=(payload.get('filings') or {}).get('files') or []
    names=[]
    for item in files:
        filename=item.get('name','')
        if re.fullmatch(r'CIK\d{10}-submissions-\d{3}\.json',filename):
            names.append(filename)
    return list(dict.fromkeys(names))


def extract_older(payload, today=None):
    """A secondary filing JSON contains arrays at its root, unlike the main JSON."""
    wrapper={'cik':CIK,'name':'ArcelorMittal S.A.',
             'filings':{'recent':payload}}
    return extract(wrapper,today)


def run(session=None):
    setup_logging('sec_reports');errors=[];updated=0;processed=0
    try:
        contact=os.environ.get('SEC_USER_AGENT','').strip()
        if not contact or '@' not in contact:
            raise ValueError('SEC_USER_AGENT must contain a valid contact email (Actions secret)')
        c=session or requests.Session()
        response=c.get(URL,timeout=35,headers={'User-Agent':contact})
        response.raise_for_status()
        main=response.json()
        candidate=extract(main)
        # SEC's recent[] is not a 20-year archive. Retrieve historical pages explicitly.
        for filename in historic_submission_files(main):
            try:
                r=c.get(f'https://data.sec.gov/submissions/{filename}',timeout=35,
                        headers={'User-Agent':contact,
                                 'Accept':'application/json'})
                r.raise_for_status()
                candidate.extend(extract_older(r.json()))
            except (requests.RequestException,ValueError,KeyError,TypeError) as exc:
                errors.append(f'SEC older submissions {filename}: {exc}')
        processed=len(candidate)
        if not candidate:raise ValueError('No eligible annual 20-F indexes in recent SEC submissions')
        data=load('reports_index.json',{'schema_version':'4.0','records':[]})
        index={(x['company'],x['period'],x['source_url']):x for x in data.get('records',[])}
        for entry in candidate:
            key=(entry['company'],entry['period'],entry['source_url'])
            if key not in index:index[key]=entry;updated+=1
        if updated:
            data['records']=sorted(index.values(),key=lambda x:(x['company'],x['period'],x['source_url']))
            save('reports_index.json',data)
    except (ValueError,KeyError,requests.RequestException) as exc:
        errors.append(f'SEC reports source: {exc}');logging.warning(errors[-1])
    report_attempt('sec_reports',processed,updated,errors)
    return not errors

if __name__=='__main__':sys.exit(0 if run() else 1)
