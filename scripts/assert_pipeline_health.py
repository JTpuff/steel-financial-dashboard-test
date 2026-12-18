"""Action guard: committing diagnostics is never equivalent to source success."""
import argparse
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import load

def check(*tasks):
    data=load('update_status.json',{'tasks':{}}).get('tasks',{})
    failed=[]
    for task in tasks:
        status=data.get(task,{}).get('status')
        if status not in ('updated','no_new_data','success'):
            failed.append(f'{task}: {status or "not run"}')
    return failed

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('tasks',nargs='+')
    args=p.parse_args();bad=check(*args.tasks)
    if bad:
        print('Source attempts had failures despite preserved data: '+'; '.join(bad),file=sys.stderr)
        sys.exit(1)
    print('Source attempt status valid; see changed_records for actual ingestion. No new data != data updated.')
