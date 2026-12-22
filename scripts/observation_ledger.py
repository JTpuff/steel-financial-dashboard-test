"""Append-only financial observation ledger; no automatic promotion to verified.

The ledger is separate from existing JSON datasets. All amounts are original-unit strings.
"""
import json
import os
import tempfile
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

REQUIRED = ('company', 'metric', 'period_start', 'period_end', 'period_type',
            'scope', 'currency', 'unit', 'value', 'source_url', 'source_document',
            'source_page', 'extraction_method', 'verification_status', 'revision')
STATUSES = {'candidate', 'review_required', 'verified', 'rejected'}
PERIODS = {'annual', 'quarter', 'ytd'}


def validate(record):
    missing = [key for key in REQUIRED if key not in record or record[key] is None or record[key] == '']
    if missing:
        raise ValueError('Missing provenance fields: ' + ', '.join(missing))
    if record['verification_status'] not in STATUSES:
        raise ValueError('Invalid verification status')
    if record['period_type'] not in PERIODS:
        raise ValueError('Invalid period type')
    if record['verification_status'] == 'verified' and not all(record.get(k) for k in ('reviewed_by', 'reviewed_at')):
        raise ValueError('Verified records require reviewer identity and timestamp')
    try:
        start, end = date.fromisoformat(record['period_start']), date.fromisoformat(record['period_end'])
        if start > end:
            raise ValueError('Period start after end')
        amount = Decimal(str(record['value']))
        if not amount.is_finite():
            raise ValueError('Non-finite value')
    except (InvalidOperation, TypeError) as exc:
        raise ValueError('Invalid numeric value') from exc
    if not isinstance(record['revision'], (str, int)):
        raise ValueError('Invalid revision')
    return record


def identity(record):
    return tuple(str(record[k]) for k in ('company', 'metric', 'period_start', 'period_end',
                                          'period_type', 'scope', 'currency', 'unit',
                                          'source_document', 'revision'))


def append(path, incoming):
    """Idempotent append. Conflict aborts without modifying file; caller serializes writers."""
    path = Path(path)
    existing = []
    if path.exists():
        existing = json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(existing, list):
            raise ValueError('Ledger must be a JSON array')
    indexed = {}
    for record in existing:
        validate(record)
        key = identity(record)
        if key in indexed and indexed[key] != record:
            raise ValueError('Conflicting existing ledger records')
        indexed[key] = record
    additions = []
    for record in incoming:
        validate(record)
        key = identity(record)
        if key in indexed:
            if indexed[key] != record:
                raise ValueError('Conflicting revision: never overwrite an observation')
            continue
        indexed[key] = record
        additions.append(record)
    if not additions:
        return 0
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix='.ledger-', dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            json.dump(existing + additions, stream, ensure_ascii=False, indent=2)
            stream.write('\n')
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, path)
    finally:
        if os.path.exists(temp_name):
            os.unlink(temp_name)
    return len(additions)
