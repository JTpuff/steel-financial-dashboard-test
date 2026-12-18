"""Store only an explicitly verified official USD/CNY parity quote.

Supply via --rate/--date/--source-url from inspected CFETS disclosure; no unsourced fallback.
"""
import argparse,sys,logging
from datetime import date
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import load,save,setup_logging,report_attempt,utcnow

def run(rate,date_str,source):
    setup_logging('fx');errors=[];changed=0
    if rate is None or date_str is None or source is None:
        errors.append('No verified official CFETS rate provided; previous FX quote retained')
    else:
        try:
            if not (0 < rate < 100):raise ValueError('invalid rate')
            if date.fromisoformat(date_str)>date.today():raise ValueError('future FX date')
            if not source.startswith('https://'):raise ValueError('official source URL required')
            cur=load('fx.json',{});
            doc={**cur,'source':source,'source_type':'CFETS manually verified disclosure','rate_date':date_str,'quote':'CNY per USD','cny_per_usd':rate,'status':'validated','retrieved_at':utcnow()}
            changed=int(save('fx.json',doc))
        except ValueError as e:errors.append(str(e))
    report_attempt('fx',int(bool(rate)),changed,errors)
    return not errors
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--rate',type=float);p.add_argument('--date');p.add_argument('--source-url')
    a=p.parse_args();sys.exit(0 if run(a.rate,a.date,a.source_url) else 1)
