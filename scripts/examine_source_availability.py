"""Read-only remote reachability probe, never writes financial data or claims online deployment.

This tool tests HTTP availability in the *current* environment only.
"""
import json
from datetime import datetime,timezone
from pathlib import Path
import requests
from urllib.parse import urlparse

targets={
 'GitHub repository public page':'https://github.com/jtpuff/steel-financial-dashboard',
 'GitHub Pages public site':'https://jtpuff.github.io/steel-financial-dashboard/',
 'Yahoo chart endpoint':'https://query1.finance.yahoo.com/v8/finance/chart/MT?range=5d&interval=1d',
 'SEC companyfacts':'https://data.sec.gov/api/xbrl/companyfacts/CIK0001243429.json',
 'ECB currency feed':'https://data-api.ecb.europa.eu/service/data/EXR/D.USD.EUR.SP00.A?format=csvdata&lastNObservations=1',
 'ArcelorMittal issuer PDF':'https://cdn.arcelormittal.com/media/g5obzl05/annual-report-2025.pdf',
}
result={'checked_at_utc':datetime.now(timezone.utc).isoformat(),'environment':'current sandbox, NOT GitHub-hosted Actions', 'results':[]}
for label,url in targets.items():
    entry={'service':label,'url':url,'status':'not_verified'}
    try:
        r=requests.get(url,timeout=14,headers={'User-Agent':'Mozilla/5.0 (SteelDashboard publicly available source probe)'},stream=True)
        entry.update(http_status=r.status_code,status=('reachable' if r.ok else 'http_error'))
        r.close()
    except requests.RequestException as e:
        entry.update(status='connection_error',error=str(e)[:400])
    result['results'].append(entry)
Path('SOURCE_PROBE_LOCAL.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
print(*(f"{r['service']}: {r['status']} {r.get('http_status','')}" for r in result['results']),sep='\n')
