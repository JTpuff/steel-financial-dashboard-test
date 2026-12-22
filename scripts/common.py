"""Atomic data writes, coverage status, source contract, and logs."""
from __future__ import annotations
import json, logging, os, tempfile
from datetime import datetime, timezone
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
LOGS = ROOT / 'logs'
LOGS.mkdir(exist_ok=True)


def utcnow():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def setup_logging(task):
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s',
                        handlers=[logging.StreamHandler(), logging.FileHandler(LOGS / f'{task}.log')])


def load(filename, default=None):
    p = DATA / filename
    return json.loads(p.read_text(encoding='utf-8')) if p.exists() else default


def save(filename, obj):
    p = DATA / filename
    contents = json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + '\n'
    if p.exists() and p.read_text(encoding='utf-8') == contents:
        return False
    with tempfile.NamedTemporaryFile('w', encoding='utf-8', dir=p.parent, delete=False) as f:
        f.write(contents)
        temp = Path(f.name)
    os.replace(temp,p)
    return True


def upsert_existing(existing, new_records, keys):
    """Fail closed: retain higher-trust observations and all prior missing values.

    Same-rank conflicting changes need a fresh disclosure date rather than silently
    replacing an earlier record. This is a defensive merge, not a verification step.
    """
    index={tuple(r.get(k) for k in keys):r for r in existing}
    rank={'model_reference_only':0,'parsed':1,'validated':2,'published':3,'independently_verified':4}
    count=0
    for r in new_records:
        if r.get('value') is None:continue
        key=tuple(r.get(k) for k in keys)
        prior=index.get(key)
        if prior is not None:
            a=rank.get(prior.get('verification_status'),0)
            b=rank.get(r.get('verification_status'),0)
            if a>b:continue
            if prior.get('value') != r.get('value') and a==b:
                if not prior.get('disclosure_date') or not r.get('disclosure_date') or r['disclosure_date']<=prior['disclosure_date']:
                    continue
            if prior == r:continue
            # Rerun with same source must not change value only due to extraction time.
            if all(prior.get(k)==r.get(k) for k in set(prior)|set(r) if k!='extraction_date'):
                continue
        index[key]=r;count+=1
    return list(index.values()),count


def report_attempt(task, processed, changed, errors):
    states = load('update_status.json', {'tasks':{}})
    states.setdefault('tasks',{})[task] = {
        'last_attempt':utcnow(), 'processed':processed,'changed_records':changed,
        'errors':errors[:40], 'status':'partial_error' if errors else ('updated' if changed else 'no_new_data')
    }
    if changed:states['tasks'][task]['last_successful_update']=utcnow()
    # A per-step run id disambiguates multiple attempts within the same second.
    # Omitted for the older standalone workflows to preserve their status schema.
    if os.environ.get('PIPELINE_STEP_ID'):
        states['tasks'][task]['pipeline_step_id'] = os.environ['PIPELINE_STEP_ID']
    save('update_status.json', states)
    return not errors
