"""Append-only financial observations with explicit provenance and review state.

This module does not promote extracted candidates to verified facts automatically.
"""
import hashlib
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path

REQUIRED = ('company', 'metric', 'period', 'value', 'currency', 'unit', 'scope', 'source_document', 'source_url', 'verification_status')
ALLOWED = {'candidate', 'parsed', 'validated', 'verified'}


def fingerprint(row):
    fields = ('company', 'metric', 'period', 'scope', 'source_document', 'source_url', 'revision', 'reporting_basis')
    payload = json.dumps({key: row.get(key) for key in fields}, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(payload.encode('utf-8')).hexdigest()


def validate(row):
    missing = [key for key in REQUIRED if row.get(key) is None or row.get(key) == '']
    if missing:
        raise ValueError('Missing required fields: ' + ', '.join(missing))
    if row['verification_status'] not in ALLOWED:
        raise ValueError('Unknown verification status')
    if isinstance(row['value'], bool) or not isinstance(row['value'], (int, float)):
        raise ValueError('Observation value must be numeric')
    if row['verification_status'] == 'verified' and not all(row.get(k) for k in ('reviewer', 'reviewed_at', 'source_page')):
        raise ValueError('Verified facts require reviewer, review time and source page')


def append(path, rows):
    """Idempotently append facts; reject silent revision of existing facts.

    Caller must serialize concurrent writers externally (e.g. workflow concurrency group).
    """
    path = Path(path)
    existing = json.loads(path.read_text(encoding='utf-8')) if path.exists() else {'schema_version': 1, 'observations': []}
    if existing.get('schema_version') != 1 or not isinstance(existing.get('observations'), list):
        raise ValueError('Unsupported observation store schema')
    current = {fingerprint(row): row for row in existing['observations']}
    added = 0
    for raw in rows:
        row = dict(raw)
        validate(row)
        key = fingerprint(row)
        if key in current:
            if any(current[key].get(k) != v for k, v in row.items()):
                raise ValueError('Existing observation conflicts; supply a new revision')
            continue
        row['observation_id'] = key
        row['ingested_at'] = datetime.now(timezone.utc).isoformat()
        existing['observations'].append(row)
        current[key] = row
        added += 1
    if not added:
        return 0
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix='.observations-', dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            json.dump(existing, stream, ensure_ascii=False, indent=2, allow_nan=False)
            stream.write('\n')
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    return added
