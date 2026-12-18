"""Validate and ingest issuer/regulator CSV facts. No unverified automatic number extraction."""
import csv,logging,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import load,save,setup_logging,report_attempt,upsert_existing,utcnow,ROOT
from derive_financials import derive_all
FIELDS={'company','metric','value','currency','unit','period','reporting_basis','scope','source_url','source_document','disclosure_date','verification_status'}

def ingest_file(path, known):
    rows=[];errors=[]
    with path.open(encoding='utf-8-sig',newline='') as f:
        rd=csv.DictReader(f)
        if not FIELDS.issubset(rd.fieldnames or []):return [],[f'{path.name}: missing required columns']
        for line,row in enumerate(rd,2):
            try:
                missing=[x for x in FIELDS if not str(row.get(x) or '').strip()]
                if missing:raise ValueError('missing '+','.join(sorted(missing)))
                if row['company'] not in known:raise ValueError('unknown company')
                if not row['source_url'].startswith('https://'):raise ValueError('source must be https://')
                if row['verification_status'] not in ('parsed','validated'):raise ValueError('unsupported verification status')
                val=float(row['value'])
                if not (-1e15<val<1e15):raise ValueError('non-finite value')
                row['value']=val;row['extraction_date']=utcnow();row['source_type']='issuer_or_regulator_csv'
                row['calculation_method']='reported';rows.append(row)
            except (ValueError, TypeError) as e:errors.append(f'{path.name}:{line} {e}')
    return rows,errors

def run():
    setup_logging('financials');doc=load('dashboard.json',{'records':[]});records=doc.get('records',[])
    files=sorted((ROOT/'imports/financials').glob('*.csv'))
    new=[];errors=[]
    for f in files:
        rows,bad=ingest_file(f,{x['id'] for x in load('companies.json')});new.extend(rows);errors.extend(bad)
    keys=('company','metric','period','reporting_basis','scope','currency','unit')
    current_index={tuple(r.get(k) for k in keys):r for r in records}
    revisions=load('financial_revisions.json',{'records':[]})
    existing_revisions={tuple(r.get(k) for k in keys)+(r.get('disclosure_date'),r.get('source_url')) for r in revisions['records']}
    for r in new:
        k=tuple(r.get(q) for q in keys)
        old=current_index.get(k)
        if old and (old.get('value')!=r['value'] or old.get('source_url')!=r.get('source_url')):
            revision_id=k+(old.get('disclosure_date'),old.get('source_url'))
            if revision_id not in existing_revisions:
                revisions['records'].append(old);existing_revisions.add(revision_id)
    if revisions['records']:save('financial_revisions.json',revisions)
    merged,updated=upsert_existing(records,new,keys)
    calculated=derive_all(merged)
    merged,derived_updated=upsert_existing(merged,calculated,keys)
    updated+=derived_updated
    if updated:
        doc['records']=sorted(merged,key=lambda x:(x['company'],x['metric'],x['period']))
        doc['last_successful_update']=utcnow();save('dashboard.json',doc)
    logging.info('files=%s parsed=%s updated=%s errors=%s',len(files),len(new),updated,len(errors))
    report_attempt('financials',len(new),updated,errors)
    return not errors
if __name__=='__main__':sys.exit(0 if run() else 1)
