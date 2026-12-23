"""Fail-closed read-only validation for the V4 verified observation feed."""
import json
from pathlib import Path
from urllib.parse import urlparse


def validate(path):
    observations = json.loads(Path(path).read_text(encoding='utf-8'))
    if not isinstance(observations, list):
        raise ValueError('Verified feed must be a JSON array')
    keys = set()
    for index, row in enumerate(observations):
        if not isinstance(row, dict):
            raise ValueError(f'Row {index} is not an object')
        if row.get('status') != 'Verified':
            raise ValueError(f'Row {index} is not Verified')
        url = row.get('source_url')
        if not isinstance(url, str) or urlparse(url).scheme != 'https' or not urlparse(url).netloc:
            raise ValueError(f'Row {index} lacks HTTPS provenance')
        page = row.get('pdf_page')
        if type(page) is not int or page < 1:
            raise ValueError(f'Row {index} lacks valid PDF page')
        for field in ('company_id', 'fiscal_year', 'metric', 'value', 'unit'):
            if row.get(field) is None or row.get(field) == '':
                raise ValueError(f'Row {index} lacks {field}')
        key = (row['company_id'], row['fiscal_year'], row['metric'])
        if key in keys:
            raise ValueError(f'Duplicate verified observation: {key}')
        keys.add(key)
    return len(observations)


if __name__ == '__main__':
    print('Verified observations validated:', validate(Path(__file__).resolve().parents[1] / 'data/v4_verified_observations.json'))
