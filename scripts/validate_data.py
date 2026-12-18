"""Validate source provenance, uniqueness, financial identities and emit coverage by company."""
import sys,json,logging,hashlib
from pathlib import Path
from datetime import date
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import load,save,setup_logging,report_attempt,utcnow,ROOT

def run():
    setup_logging('validation');companies=load('companies.json');data=load('dashboard.json',{'records':[]}).get('records',[])
    prices=load('prices.json',{'records':[]}).get('records',[])
    fx_history=load('fx_history.json',{'records':[]}).get('records',[])
    discoveries=load('discovered_reports.json',{'records':[]}).get('records',[])
    reports=load('reports_index.json',{'records':[]}).get('records',[])
    segments=load('segments.json',{'records':[]}).get('records',[])
    errors=[]; warnings=[];result=[];start=date.today().year-20; years=[str(x) for x in range(start,start+20)]
    # 2026 current fiscal year => 2006–2025 full years.
    seen=set();by_group={};known={c['id'] for c in companies}
    for r in data:
        key=tuple(r.get(k) for k in ('company','metric','period','scope','reporting_basis','currency'))
        if key in seen:errors.append('Duplicate '+repr(key))
        if r.get('company') not in known:errors.append('Unknown company '+repr(key))
        if not isinstance(r.get('value'),(int,float)) or isinstance(r.get('value'),bool):errors.append('Non-numeric value '+repr(key))
        if not str(r.get('source_url') or '').startswith('https://'):errors.append('Non-https provenance '+repr(key))
        if not r.get('unit') or not r.get('reporting_basis') or not r.get('scope'):errors.append('Missing unit/basis/scope '+repr(key))
        seen.add(key)
        if r.get('verification_status') not in ('parsed','validated','published','independently_verified'):
            errors.append('Invalid published status '+repr(key))
        if r.get('value') is None or r.get('source_url') is None:errors.append('Missing numeric/provenance '+repr(key))
        g=tuple(r.get(k) for k in ('company','period','scope','reporting_basis','currency'))
        by_group.setdefault(g,{})[r.get('metric')]=r['value']
    for (company,period,scope,basis,currency),vals in by_group.items():
        for label,parts,op in [
            ('Assets=Liabilities+Equity',('total_assets','total_liabilities','total_equity'),lambda a:a[0]-a[1]-a[2]),
            ('Gross profit',('revenue','cost_of_sales','gross_profit'),lambda a:a[0]-a[1]-a[2]),
            ('EBITDA Margin',('ebitda','revenue','ebitda_margin'),lambda a:a[0]/a[1]-a[2] if a[1] else float('inf'))]:
            if all(p in vals for p in parts):
                diff=op([vals[p] for p in parts]);tol=max(0.001,0.0001*max(abs(vals[parts[0]]),1))
                if abs(diff)>tol:warnings.append(f'Anomaly {company}/{period}/{label} {diff:.4g}; preserved source values')
    for fx in fx_history:
        if fx.get('date','9999') > date.today().isoformat() or fx.get('cny_per_usd',0)<=0:errors.append('Invalid FX cross date/value')
    for report in reports:
        if report.get('download_status')=='downloaded':
            archived=report.get('archive_path')
            if not archived or not str(archived).startswith('reports/') or '..' in Path(archived).parts:
                errors.append('Invalid archived PDF reference '+repr(archived));continue
            file=ROOT/archived
            if not file.is_file() or (report.get('sha256') and hashlib.sha256(file.read_bytes()).hexdigest()!=report['sha256']):
                errors.append('Missing or hash-mismatched archived PDF '+repr(archived))
    for p in prices:
        c=next((x for x in companies if x['id']==p.get('company')),None)
        if not c or p.get('currency')!=c['trade_currency'] or p.get('date','9999')>date.today().isoformat() or p.get('close',0)<=0 or p.get('price_type') not in ('raw_unadjusted_eod','adjusted_eod','vendor_eod_adjustment_unspecified'):
            errors.append('Invalid price observation '+repr((p.get('company'),p.get('date'))))
    for sh in load('prices.json',{}).get('shares_outstanding',[]):
        c=next((x for x in companies if x['id']==sh.get('company')),None)
        if not c or sh.get('type')!='issued_outstanding' or sh.get('market')!=c['market'] or sh.get('count',0)<=0 or sh.get('date','9999')>date.today().isoformat():
            errors.append('Invalid issued share record '+repr((sh.get('company'),sh.get('date'))))
    for d in discoveries:
        if d.get('verification_status')!='discovered' or d.get('download_status') not in ('discovered_unreviewed','downloaded_unreviewed'):
            errors.append('Discovery improperly marked verified '+repr(d.get('source_url')))
        if d.get('download_status')=='downloaded_unreviewed':
            archived=d.get('archive_path')
            if (not archived or not str(archived).startswith('reports/')
                    or '..' in Path(archived).parts):
                errors.append('Invalid unreviewed PDF archive reference '+repr(archived))
            else:
                file=ROOT/archived
                if not file.is_file() or not d.get('sha256') or hashlib.sha256(file.read_bytes()).hexdigest()!=d['sha256']:
                    errors.append('Unreviewed PDF missing/hash mismatch '+repr(archived))
    for company in companies:
        cid=company['id'];rows=[r for r in data if r['company']==cid];pp=[r for r in prices if r['company']==cid]
        rr=[r for r in reports if r['company']==cid and r.get('download_status') in ('downloaded','linked_html','linked_pdf_not_archived')]
        annual={r['period'][:4] for r in rows if r['period'].endswith('A')}
        verified={r['period'][:4] for r in rows if r['period'].endswith('A') and r.get('verification_status')=='independently_verified'}
        quarters={r['period'] for r in rows if 'Q' in r['period']}
        price_years={r['date'][:4] for r in pp}
        status={'company':cid,'target_full_years':years,'annual_actual_years':sorted(annual),'annual_verified_years':sorted(verified),'annual_coverage':len(annual & set(years)),'annual_verified_coverage':len(verified & set(years)),'quarterly_actual_periods':sorted(quarters),'quarterly_coverage':len(quarters),'price_coverage_years':sorted(price_years),'price_observation_count':len(pp),'report_count':len([r for r in rr if r.get('download_status') in ('downloaded','linked_html')]),'source_report_links':len(rr),'fx_daily_observations':len(fx_history),'segment_count':len([r for r in segments if r['company']==cid]),'unreviewed_discovered_reports':len([r for r in discoveries if r['company']==cid]),'missing_years':sorted(set(years)-annual),'missing_metrics':sorted(set(['revenue','ebitda','nfd','roce','roe','fcf'])-{r['metric'] for r in rows})}
        result.append(status)
    coverage={'generated_at':utcnow(),'target_years':years,'target_company_years':len(companies)*len(years),'actual_company_years':sum(r['annual_coverage'] for r in result),'verified_company_years':sum(r['annual_verified_coverage'] for r in result),'companies':result,'validation_errors':errors,'anomalies':warnings,'reference_model_excluded':True,'notes':'Only published issuer/regulator records count, model reference data excluded.'}
    save('data_coverage.json',coverage)
    table=['# Data Coverage Report','',f'As of {coverage["generated_at"]}. Full fiscal years: {years[0]}–{years[-1]}.','',f'Target company-years: {coverage["target_company_years"]}; actual: {coverage["actual_company_years"]}; independently verified: {coverage["verified_company_years"]}.','', '| Company | Annual /20 | Independently verified /20 | Quarterly periods | Price observations | Archived/HTML | Source report links |', '|---|---:|---:|---:|---:|---:|---:|']
    for r in result:table.append(f'| {r["company"]} | {r["annual_coverage"]} | {r["annual_verified_coverage"]} | {r["quarterly_coverage"]} | {r["price_observation_count"]} | {r["report_count"]} | {r["source_report_links"]} |')
    table+=['','Model reference observations are separate from verified coverage. Missing years per company are recorded in data/data_coverage.json.','','Errors: '+str(len(errors))+'; anomalies: '+str(len(warnings))+'.']
    (ROOT/'DATA_COVERAGE_REPORT.md').write_text('\n'.join(table)+'\n')
    logging.info('coverage %d/%d, validation errors %d, anomalies %d',coverage['actual_company_years'],coverage['target_company_years'],len(errors),len(warnings))
    report_attempt('validation',len(data),0,errors)
    return not errors
if __name__=='__main__':sys.exit(0 if run() else 1)
