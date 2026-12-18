"""Official-first report link discovery, with issuer-site fallback.

Only link explicitly present in a fetched page. Do not extrapolate URLs or dates.
This is discovery, NOT a claim that the linked document has been archived.
"""
import logging
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin,urlparse
from datetime import date
import requests
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import load,save,setup_logging,report_attempt,utcnow

class Links(HTMLParser):
    def __init__(self):super().__init__();self.links=[];self.href=None;self.text=[]
    def handle_starttag(self,tag,attrs):
        if tag=='a':self.href=dict(attrs).get('href');self.text=[]
    def handle_data(self,data):
        if self.href is not None:self.text.append(data)
    def handle_endtag(self,tag):
        if tag=='a' and self.href is not None:
            self.links.append((self.href,' '.join(self.text).strip()));self.href=None;self.text=[]

TERMS=re.compile(r'annual report|annual results|interim report|quarterly report|年(度|报)报告|年度报告|季度报告|中期报告|半年度报告|20-f|6-k',re.I)
YEAR=re.compile(r'(?<!\d)(20(?:0[6-9]|1\d|2[0-6]))(?!\d)')

def discover_from_html(html,base,company,host_allowlist=None,today=None):
    today=today or date.today()
    parser=Links();parser.feed(html)
    found=[]
    for href,text in parser.links:
        absolute=urljoin(base,href)
        p=urlparse(absolute)
        if p.scheme!='https' or not p.netloc or (host_allowlist and p.hostname not in host_allowlist):continue
        if not TERMS.search(text+' '+p.path):continue
        match=YEAR.search(text+' '+p.path)
        if not match:continue
        year=int(match.group(1))
        if year>today.year:continue
        is_pdf=p.path.lower().endswith('.pdf')
        found.append({'company':company,'period':f'{year}A','type':'pdf' if is_pdf else 'html',
          'source_url':absolute,'version':'Link discovered on official issuer/regulator page; report type and period need review',
          'source_type':'official_index_discovery','disclosure_date':None,
          'download_status':'discovered_unreviewed','verification_status':'discovered',
          'discovered_at':utcnow(),'discovered_from':base,'link_text':text[:180]})
    return list({x['source_url']:x for x in found}.values())

def run(session=None):
    setup_logging('discover_reports');session=session or requests.Session()
    companies=load('companies.json');existing=load('report_candidates.json',{'records':[]})
    # Unreviewed discovery only: never contaminate vetted archive candidate list.
    index=load('discovered_reports.json',{'records':[]});found={x['source_url']:x for x in index.get('records',[])}
    errors=[];processed=0;added=0
    for company in companies:
        cid=company['id']; sources=[('regulator',company.get('primary_regulator')),
                                      ('investor_relations',company.get('investor_relations')),
                                      ('issuer_website',company.get('website'))]
        # A regulator query that fails must not prevent fallback to an issuer website.
        any_working=False
        for source,url in sources:
            if not url:continue
            try:
                response=session.get(url,timeout=20,headers={'User-Agent':'Mozilla/5.0 (SteelDashboard publicly available reports)'})
                response.raise_for_status()
                if 'html' not in response.headers.get('Content-Type','').lower():raise ValueError('not HTML index')
                any_working=True;processed+=1
                for row in discover_from_html(response.text,response.url,cid):
                    row['index_source_type']=source
                    if row['source_url'] not in found:found[row['source_url']]=row;added+=1
            except (requests.RequestException,ValueError) as exc:
                errors.append(f'{cid} {source}: {exc}')
                logging.warning(errors[-1])
        if not any_working:logging.warning('%s no accessible official index; previous discoveries retained',cid)
    if added:save('discovered_reports.json',{'schema_version':'4.0','records':sorted(found.values(),key=lambda x:(x['company'],x['period'],x['source_url']))})
    report_attempt('discover_reports',processed,added,errors)
    return not errors

if __name__=='__main__':sys.exit(0 if run() else 1)
