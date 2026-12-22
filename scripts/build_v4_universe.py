"""Generate V4-specific dashboard data without modifying legacy datasets.

This is a scoped migration artifact, not evidence of verified financial coverage.
"""
import argparse
import json
import os
import tempfile
from pathlib import Path
from scripts.preview_v4_migration import preview
from scripts.v4_coverage import build

ROOT = Path(__file__).resolve().parents[1]


def payload(root=ROOT):
    root = Path(root)
    universe = preview(root)
    observations_path = root / 'data' / 'v4_verified_observations.json'
    observations = []
    if observations_path.exists():
        data = json.loads(observations_path.read_text(encoding='utf-8'))
        if not isinstance(data, list):
            raise ValueError('Verified observations must be a JSON array')
        observations = data
    companies = universe['companies']
    matrix = build(companies, observations)
    return {'schema_version': 1, 'target_years': [2006, 2025],
            'companies': companies, 'legacy_issuers_preserved': universe['archived_legacy_issuers'],
            'coverage': matrix, 'verified_company_years': sum(r['status'] == 'verified' for r in matrix),
            'warning': 'Coverage is a status scaffold; missing facts are not fabricated.'}


def write_atomic(destination, value):
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix='.v4-', dir=destination.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            json.dump(value, stream, ensure_ascii=False, indent=2)
            stream.write('\n')
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, destination)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--output', type=Path, help='Output outside legacy data files')
    args = parser.parse_args()
    result = payload(args.root)
    if args.output:
        resolved = args.output.resolve()
        protected = {(args.root / 'data' / name).resolve() for name in ('companies.json', 'dashboard.json', 'prices.json')}
        if resolved in protected:
            parser.error('Refusing to overwrite a legacy dataset')
        write_atomic(resolved, result)
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
