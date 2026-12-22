"""Read-only preview of V4 issuer migration. Legacy records remain untouched."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def preview(root=ROOT):
    root = Path(root)
    current = json.loads((root / 'data/companies.json').read_text(encoding='utf-8'))
    target = json.loads((root / 'config/v4_target_companies.json').read_text(encoding='utf-8'))
    old = {row['id']: row for row in current}
    ids = [row['id'] for row in target]
    if len(ids) != 10 or len(set(ids)) != 10 or len({row['ticker'] for row in target}) != 10:
        raise ValueError('V4 target must have 10 unique issuer IDs and tickers')
    migrated = []
    for row in target:
        legacy = old.get(row['id'], {})
        migrated.append({**legacy, **row, 'data_migration_status': 'existing' if legacy else 'new_unpopulated'})
    return {'companies': migrated,
            'archived_legacy_issuers': [row for row in current if row['id'] not in ids],
            'warning': 'Preview only: no data has been migrated or verified.'}


if __name__ == '__main__':
    print(json.dumps(preview(), ensure_ascii=False, indent=2))
