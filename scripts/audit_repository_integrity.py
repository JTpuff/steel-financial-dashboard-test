#!/usr/bin/env python3
"""Read-only preservation inventory. Never rewrites source files or asserts verification."""
import argparse
import hashlib
import json
from pathlib import Path

DATA_DIRS = ('data', 'reports', 'imports')


def audit(root: Path):
    root = root.resolve()
    files = []
    for folder in DATA_DIRS:
        base = root / folder
        if not base.exists():
            continue
        for path in sorted(base.rglob('*')):
            if not path.is_file() or path.is_symlink():
                continue
            digest = hashlib.sha256()
            with path.open('rb') as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b''):
                    digest.update(chunk)
            item = {'path': path.relative_to(root).as_posix(), 'bytes': path.stat().st_size,
                    'sha256': digest.hexdigest()}
            if path.suffix.lower() == '.json' and path.stat().st_size < 50_000_000:
                try:
                    with path.open(encoding='utf-8') as stream:
                        obj = json.load(stream)
                    item['json_type'] = type(obj).__name__
                    if isinstance(obj, list):
                        item['top_level_records'] = len(obj)
                    elif isinstance(obj, dict):
                        item['top_level_keys'] = sorted(obj.keys())
                        item['array_lengths'] = {k: len(v) for k, v in obj.items() if isinstance(v, list)}
                except (ValueError, UnicodeError) as exc:
                    item['json_error'] = str(exc)
            if path.suffix.lower() == '.pdf':
                with path.open('rb') as stream:
                    item['pdf_header_valid'] = stream.read(5) == b'%PDF-'
                    stream.seek(max(0, path.stat().st_size - 2048))
                    item['pdf_trailer_present'] = b'%%EOF' in stream.read()
            files.append(item)
    return {'schema_version': 1, 'scope': list(DATA_DIRS), 'file_count': len(files),
            'total_bytes': sum(item['bytes'] for item in files), 'files': files,
            'note': 'Hash inventory only. No observation is classified as independently verified.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--output', type=Path, help='Optional manifest output; must be outside source inventory folders')
    args = parser.parse_args()
    report = audit(args.root)
    payload = json.dumps(report, ensure_ascii=False, indent=2) + '\n'
    if args.output:
        target = args.output.resolve()
        for folder in DATA_DIRS:
            if target.is_relative_to((args.root / folder).resolve()):
                parser.error('Output must not be inside an inventoried source directory')
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(payload, encoding='utf-8')
    else:
        print(payload, end='')


if __name__ == '__main__':
    main()
