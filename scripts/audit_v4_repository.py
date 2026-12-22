"""Read-only repository audit; never modifies historical datasets."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def audit(root=ROOT):
    root = Path(root)
    target = json.loads((root / 'config/v4_target_companies.json').read_text())
    existing = json.loads((root / 'data/companies.json').read_text())
    target_ids = {r['id'] for r in target}
    existing_ids = {r['id'] for r in existing}
    if len(target_ids) != 10 or len({r['ticker'] for r in target}) != 10:
        raise ValueError('Expected 10 unique company IDs and tickers')
    files = []
    for folder in ('data', 'reports', 'imports', 'financial_models', 'scripts', 'tests', '.github/workflows'):
        for path in sorted((root / folder).rglob('*')):
            if path.is_file() and '__pycache__' not in path.parts:
                files.append({'path': path.relative_to(root).as_posix(), 'bytes': path.stat().st_size,
                              'sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
    return {'target_years': [2006, 2025], 'target_company_years': 200,
            'missing_target_ids': sorted(target_ids - existing_ids),
            'legacy_ids_to_preserve': sorted(existing_ids - target_ids),
            'file_count': len(files), 'pdf_count': sum(f['path'].lower().endswith('.pdf') for f in files),
            'files': files, 'verified_data_claim': False}

if __name__ == '__main__':
    print(json.dumps(audit(), ensure_ascii=False, indent=2))
