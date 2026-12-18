"""Action-status inventory from a manually exported `gh run list --json ...` file.

Cannot assert online verification without a real GitHub run record.
"""
import argparse
import json
from pathlib import Path

def summarise(rows):
    result=[]
    for r in rows:
        result.append({'workflow':r.get('workflowName'), 'run_id':r.get('databaseId'),
          'branch':r.get('headBranch'),'event':r.get('event'),'conclusion':r.get('conclusion'),
          'status':r.get('status'),'created_at':r.get('createdAt'),'url':r.get('url')})
    return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--runs',required=True,help='JSON exported by gh run list --json databaseId,workflowName,headBranch,event,conclusion,status,createdAt,url --limit 100')
    p.add_argument('--output',default='GITHUB_ACTIONS_ONLINE_VERIFICATION.json');args=p.parse_args()
    rows=json.loads(Path(args.runs).read_text(encoding='utf-8'))
    if not isinstance(rows,list):raise ValueError('Expected GitHub Actions run list array')
    Path(args.output).write_text(json.dumps({'source_file':args.runs,'runs':summarise(rows),'note':'A green run does not prove new financial data was ingested; inspect status/coverage and committed diff.'},ensure_ascii=False,indent=2)+'\n')
