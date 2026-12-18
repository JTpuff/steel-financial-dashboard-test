"""Optional model reference importer for the attached ArcelorMittal analyst model.

The model's extracted table text is not a substitute for independently verified issuer filings.
Reference data are segregated and NEVER published as verified dashboard.json records.
"""
import argparse, json, re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
SHEETS = {
 'P&L + reconciliations': (4, {'revenue':5,'depreciation_signed':6,'impairment_signed':7,'exceptional_signed':8,'kazakhstan_disposal_signed':9,'operating_income':11,'associates_income':14,'net_income_parent':25,'eps_basic':27,'ebitda':33,'crude_steel_production_mt':43,'steel_shipments_mt':45}),
 'BS': (None, {'total_assets':18,'short_debt':21,'long_debt':27,'total_liabilities':30,'parent_equity':32,'noncontrolling_equity':33,'total_equity':34,'cash_held_for_sale_signed':50,'cash_signed':49,'nfd':51}),
 'Cashflow': (4, {'operating_cash_flow':17,'investing_cash_flow':21,'financing_cash_flow':32,'capex_signed':19,'minority_dividends_signed':25,'fcf':38,'maintenance_capex_signed':55,'investable_cash_flow':56}),
 'ROCE and ROE': (3, {'total_equity':4,'nfd':5,'capital_employed':6,'average_capital_employed':7,'nopat':15,'roce':16,'average_parent_equity':22,'parent_net_income':23,'roe':24,'adjusted_parent_net_income':33,'adjusted_roe':34})
}
SEGMENTS = {'North America':(4,5,9,15), 'Brazil':(22,23,27,33), 'Europe':(40,41,45,51),'Sustainable Solutions':(58,59,63,None),'Mining':(67,68,72,None)}

def model_tables(text):
    tables = {}
    blocks = re.split(r'(?=^## Sheet: )', text, flags=re.M)
    for block in blocks:
        title = block.partition('\n')[0].removeprefix('## Sheet: ').strip()
        lines = {}
        if '### Styles in ' in block:
            chunk = block.split('### Styles in ',1)[1].split('### ',1)[0]
            for line in chunk.splitlines():
                if not re.match(r'^\|\d+(?:\s*§[^|]*)?\|',line):continue
                cells=line.split('|')[1:-1]
                row=re.match(r'(\d+)',cells[0])
                if row:lines[int(row.group(1))]=[re.sub(r'\s*§\{.*','',v).strip() for v in cells[1:]]
        if lines: tables[title]=lines
    return tables

def num(raw):
    if raw in ('','-','–','—','None','N/A'):return None
    try:return float(raw.replace(',','').replace(' ','').replace('%',''))
    except ValueError:return None

def run(text):
    t=model_tables(text)
    records=[]; seg=[]
    for sheet,(hdr, mapping) in SHEETS.items():
        rows=t[sheet]
        if hdr:
            headers=rows[hdr][1:]
        elif sheet=='BS':
            # BS first year has inconsistent 2015/2021 label: skip anomalous first column.
            # BS dates from row 4; 2022–2025 quarters at columns 2..17.
            headers=['unmapped']+[f'{year}Q{q}' for year in range(2022,2026) for q in range(1,5)]
        else:raise ValueError(sheet)
        if sheet=='ROCE and ROE': headers=[x for x in rows[3][1:]]
        for metric,r in mapping.items():
            values=rows.get(r,[])[1:]
            for i,v in enumerate(values):
                if i>=len(headers):continue
                p=headers[i].strip()
                if sheet in ('P&L + reconciliations','Cashflow'):
                    p=re.sub(r'([1-4])Q\s*(\d\d)$',lambda m:'20'+m[2]+'Q'+m[1],p)
                    if p.isdigit() and len(p)==4:p+='A'
                if sheet=='ROCE and ROE' and p.isdigit():p+='A'
                if not re.match(r'^20\d\d(?:A|Q[1-4])$',p):continue
                value=num(v)
                if value is None:continue
                if sheet=='ROCE and ROE' and metric in ('roce','roe','adjusted_roe'):unit='ratio'
                elif metric in ('crude_steel_production_mt','steel_shipments_mt'):unit='Mt'
                elif metric=='eps_basic':unit='USD/share'
                else:unit='USD million'
                records.append({'company':'arcelormittal','metric':metric,'period':p,'value':value,'currency':'USD','unit':unit,'scope':'ArcelorMittal consolidated group','reporting_basis':'model reference','source_document':'4q25-arcelormittal-analyst-model.xlsx','model_sheet':sheet,'model_row':r,'source_url':None,'verification_status':'model_reference_only'})
    rows=t['Input sheet segment'];cap=t['Capex']
    for name,(rrev,rop,rebitda,rton) in SEGMENTS.items():
        metrics={'revenue':rrev,'operating_income':rop,'ebitda':rebitda,'steel_shipments_kt':rton}
        for metric,r in metrics.items():
            if r is None:continue
            vals=rows[r][1:]
            for i,v in enumerate(vals):
                if i>20:continue
                period=(f'{2022+i//4}Q{1+i%4}' if i<16 else f'{2021+i-16}A')
                n=num(v)
                if n is not None:seg.append({'company':'arcelormittal','segment_id':name.lower().replace(' ','_'), 'segment_name':name,'metric':metric,'period':period,'value':n,'currency':'USD','unit':'Kt' if metric=='steel_shipments_kt' else 'USD million','source_document':'4q25-arcelormittal-analyst-model.xlsx','source_url':None,'reporting_basis':'model reference; period-specific segment definitions; not consolidated revenue','verification_status':'model_reference_only'})
    for row, name in [(4,'North America'),(5,'Brazil'),(6,'Europe'),(7,'Sustainable Solutions'),(8,'Mining'),(9,'Others')]:
        for i,v in enumerate(cap[row][1:21+1]):
            period=(f'{2022+i//4}Q{1+i%4}' if i<16 else f'{2021+i-16}A')
            n=num(v)
            if n is not None:seg.append({'company':'arcelormittal','segment_id':name.lower().replace(' ','_'),'segment_name':name,'metric':'capex','period':period,'value':n,'currency':'USD','unit':'USD million','source_document':'4q25-arcelormittal-analyst-model.xlsx','source_url':None,'reporting_basis':'model reference; historical restatement rules apply','verification_status':'model_reference_only'})
    # Disallow model-year 2025 source overwrite after 2026 etc; reference-only segregated.
    (ROOT/'data/model_reference.json').write_text(json.dumps({'reference':'4q25-arcelormittal-analyst-model.xlsx','status':'model_reference_only','records':records,'note':'Model figures are not independently verified; no source URL for individual figure.'},ensure_ascii=False,indent=2))
    (ROOT/'data/segment_model_reference.json').write_text(json.dumps({'reference':'4q25-arcelormittal-analyst-model.xlsx','status':'model_reference_only','records':seg},ensure_ascii=False,indent=2))
    return len(records),len(seg)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--extracted-text',required=True)
    args=parser.parse_args();print('Model-only figures / segments:',run(Path(args.extracted_text).read_text()))
