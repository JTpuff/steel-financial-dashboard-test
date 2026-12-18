"""Reproducible, reviewed transcription of actual annual statements in the user's files.

This script produces one provenance-bearing CSV per issuer, and NEVER fabricates
missing EBITDA, NFD, ROCE or annual share counts. Cross-check manually confirmed
P&L lines and statement accounting identities before inclusion.
"""
import csv
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
# Never publish links into the user's private OneDrive from a public GitHub Pages
# repository. These are *issuer disclosure index* URLs, not direct PDF URLs.
HKEX_INDEX='https://www.hkexnews.hk/'
MITTAL_INDEX='https://corporate.arcelormittal.com/investors'
HEADER=['company','metric','value','currency','unit','period','reporting_basis','scope','source_url','source_document','disclosure_date','verification_status']

# China Oriental: 2019–2025 issuer consolidated P&Ls, RMB thousands (÷1000 = RMB million).
# Sources are each fiscal year's PDF, not inferred from a current-year summary.
ORIENTAL={
 # year: revenue, cost_of_sales (positive), gross_profit, operating_income, net_income_parent, report authorization date
 2019:(43014224,38863112,4151112,4083672,3210309,'2020-03-31'),
 2020:(39149624,36845848,2303776,1922549,1586173,'2021-03-31'),
 2021:(51957557,47865951,4091606,3219913,2493494,'2022-03-29'),
 2022:(48620332,46867437,1752895,1075834,807507,'2023-03-31'),
 2023:(46259738,45542448,717290,-112477,-159692,'2024-03-27'),
 2024:(42957307,41184680,1772627,393024,149112,'2025-03-27'),
 2025:(40413450,37920628,2492822,797523,224959,'2026-03-30'),
}
# ArcelorMittal 2023 20-F, consolidated statements of operations (USD million).
MITTAL={
 2021:(76571,57337,19234,16976,14956),
 2022:(79844,67309,12535,10272,9302),
 2023:(68275,63538,4737,2340,919),
}
METRICS=['revenue','cost_of_sales','gross_profit','operating_income','net_income_parent']

def build():
    out=[]
    for year,(*vals,when) in ORIENTAL.items():
        assert vals[0]-vals[1]==vals[2],f'China Oriental {year}: gross profit mismatch'
        doc=f'中国东方集团：二零{ {2019:"一九",2020:"二零",2021:"二一",2022:"二二",2023:"二三",2024:"二四",2025:"二五"}[year]}年年報.pdf'
        url=HKEX_INDEX
        for metric,value in zip(METRICS,vals):
            out.append(['china_oriental',metric,value/1000,'CNY','CNY million',f'{year}A',
                'HKFRS consolidated annual report','China Oriental listed issuer consolidated',
                url,doc+' — user-held issuer annual PDF, consolidated statement of profit or loss (RMB thousands); source URL is official disclosure index, not direct PDF',
                when,'validated'])
    mit_doc='annual-report-2023_combined.pdf'
    for year,vals in MITTAL.items():
        assert vals[0]-vals[1]==vals[2],f'ArcelorMittal {year}: gross profit mismatch'
        for metric,value in zip(METRICS,vals):
            out.append(['arcelormittal',metric,value,'USD','USD million',f'{year}A',
                'IFRS annual Form 20-F','ArcelorMittal consolidated group',
                MITTAL_INDEX,mit_doc+' — user-held issuer Form 20-F, consolidated statements of operations p.246; source URL is issuer index, not direct PDF',
                '2024-02-28','validated'])
    return out

def run():
    folder=ROOT/'imports'/'financials'
    folder.mkdir(parents=True,exist_ok=True)
    path=folder/'locally_verified_annual_reports_2019_2025.csv'
    with path.open('w',encoding='utf-8',newline='') as stream:
        w=csv.writer(stream);w.writerow(HEADER);w.writerows(build())
    return path

if __name__=='__main__':print(run())
