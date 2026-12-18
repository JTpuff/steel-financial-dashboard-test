"""SEC issuer XBRL companyfacts -> sourced, conservative annual observations.

Inputs from SEC primary source; no extrapolation or invented values. Restricts FY to
an unambiguous full-year calendar accounting period from a filed 20-F. It does not
claim independent source-document verification; rows are tagged 'parsed'.
"""
import logging
import os
import math
import re
import sys
from datetime import date
from pathlib import Path
import requests
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import load,save,setup_logging,report_attempt,upsert_existing,utcnow
from derive_financials import derive_all

CIK = '0001243429'  # ArcelorMittal S.A.; confirm identity in SEC payload before import.
URL = f'https://data.sec.gov/api/xbrl/companyfacts/CIK{CIK}.json'
# Facts as presented in SEC XBRL. Mapping is deliberately narrow; some IFRS
# reporters do not furnish usable companyfacts at all.
TAGS = {
 'Revenue': 'revenue', 'RevenueFromContractsWithCustomers': 'revenue',
 'RevenueFromContractsWithCustomersExcludingAssessedTax': 'revenue',
 'ProfitLossFromOperatingActivities': 'operating_income',
 'Assets': 'total_assets', 'Liabilities': 'total_liabilities',
 'Equity': 'total_equity', 'CashAndCashEquivalents': 'cash',
 'CashAndCashEquivalentsAtCarryingValue': 'cash',
 'NetCashFlowsFromUsedInOperatingActivities': 'operating_cash_flow',
}
BALANCE = {'total_assets','total_liabilities','total_equity','cash'}

def extract(payload, today=None):
    today=today or date.today()
    entity=str(payload.get('entityName','')).lower()
    if 'arcelormittal' not in entity.replace(' ','') or str(payload.get('cik','')).zfill(10)!=CIK:
        raise ValueError('SEC issuer identity mismatch')
    facts=payload.get('facts') or {}
    selected={}
    for namespace in ('ifrs-full','us-gaap'):
        for tag,metric in TAGS.items():
            fact=facts.get(namespace,{}).get(tag)
            if not fact:continue
            # Different namespaces/tags cannot silently override one another.
            units=fact.get('units',{}).get('USD',[])
            for obs in units:
                try:
                    if obs.get('form') != '20-F' or obs.get('fp')!='FY':continue
                    fy=int(obs['fy']); start=obs.get('start');end=date.fromisoformat(obs['end'])
                    filed=date.fromisoformat(obs['filed']); accn=obs['accn']
                    value=float(obs['val'])
                    if not (2006<=fy<=today.year and end.year==fy and end.month==12 and end.day==31):continue
                    if filed>today or end>today or not math.isfinite(value) or abs(value)>1e15:continue
                    if metric not in BALANCE:
                        if start!=f'{fy}-01-01':continue  # only full FY, no YTD/Q4
                    if not re.fullmatch(r'\d{10}-\d{2}-\d{6}',accn):continue
                    key=(metric,fy)
                    # Prefer the latest filed 20-F/amendment but avoid duplicate comparable tags.
                    if key in selected:
                        prev=selected[key]
                        if prev['reporting_basis'].endswith('ifrs-full') and namespace!='ifrs-full':continue
                        if prev['disclosure_date']>=str(filed):continue
                    selected[key]={
                      'company':'arcelormittal','metric':metric,'period':f'{fy}A',
                      'value':value/1e6,'unit':'USD million','currency':'USD',
                      'reporting_basis':f'SEC XBRL {namespace}',
                      'scope':'ArcelorMittal consolidated group',
                      'source_url':f'https://www.sec.gov/Archives/edgar/data/{int(CIK)}/{accn.replace("-", "")}/{accn}-index.htm',
                      'source_document':f'SEC 20-F {accn} / {namespace}:{tag}',
                      'disclosure_date':str(filed),'extraction_date':utcnow(),
                      'verification_status':'parsed','calculation_method':'reported',
                      'source_type':'SEC_EDGAR_XBRL_companyfacts',
                      'xbrl_concept':f'{namespace}:{tag}', 'accession':accn,
                    }
                except (KeyError,ValueError,TypeError):continue
    return list(selected.values())


def run(session=None):
    setup_logging('sec_financials');errors=[];updated=0;found=0
    try:
        contact=os.environ.get('SEC_USER_AGENT','').strip()
        if not contact or '@' not in contact:
            raise ValueError('SEC_USER_AGENT must provide an identifiable contact email in GitHub Actions secret')
        client=session or requests.Session()
        response=client.get(URL,timeout=35,headers={
          'User-Agent':contact,
          'Accept':'application/json'})
        response.raise_for_status()
        incoming=extract(response.json());found=len(incoming)
        if not incoming:raise ValueError('SEC companyfacts has no matching filed annual facts')
        doc=load('dashboard.json',{'schema_version':'4.0','records':[]})
        keys=('company','metric','period','reporting_basis','scope','currency','unit')
        # Avoid duplicating the same reported metric under different basis tags.
        # A new XBRL source is retained only if issuer raw metric/period is absent;
        # reconciliation and source review must precede replacing a 2025 earnings release.
        prior={(r['company'],r['metric'],r['period']) for r in doc.get('records',[])}
        incoming=[r for r in incoming if (r['company'],r['metric'],r['period']) not in prior]
        merged,updated=upsert_existing(doc.get('records',[]),incoming,keys)
        if updated:
            doc['records']=sorted(merged,key=lambda r:(r['company'],r['metric'],r['period']))
            doc['last_successful_update']=utcnow()
            save('dashboard.json',doc)
    except (requests.RequestException,ValueError,KeyError,TypeError) as exc:
        errors.append(f'SEC issuer source: {exc}')
        logging.warning(errors[-1])
    report_attempt('sec_financials',found,updated,errors)
    return not errors
if __name__=='__main__':sys.exit(0 if run() else 1)
