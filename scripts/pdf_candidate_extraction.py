"""Conservative PDF text candidate extraction. Never publishes verified facts.

Requires pypdf. OCR and table geometry are future adapters; unrecognized PDFs
remain in review queue with errors, not invented values.
"""
import hashlib
import json
import re
from pathlib import Path

PDF_HEADER = b'%PDF-'
YEAR_RE = re.compile(r'(?<!\d)(20(?:0[6-9]|1\d|2[0-5]))(?!\d)')


def inspect_pdf(path, company, source_url):
    path = Path(path)
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    result = {'company': company, 'source_url': source_url, 'source_document': path.name,
              'sha256': digest, 'bytes': len(data), 'verification_status': 'candidate',
              'pages': [], 'review_required': True, 'errors': []}
    if not data.startswith(PDF_HEADER) or b'%%EOF' not in data[-2048:]:
        result['errors'].append('Invalid or truncated PDF')
        return result
    try:
        from pypdf import PdfReader
        reader = PdfReader(str(path), strict=True)
        for index, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ''
            result['pages'].append({'page': index, 'text': text[:50000],
                                    'year_candidates': sorted(set(YEAR_RE.findall(text))),
                                    'requires_ocr': not bool(text.strip())})
    except (ImportError, Exception) as exc:
        result['errors'].append(f'PDF text extraction unavailable: {type(exc).__name__}: {exc}')
    return result


def save_candidate(path, record):
    """Save a separate candidate file, refusing to replace an existing revision."""
    if record.get('verification_status') != 'candidate' or not record.get('review_required'):
        raise ValueError('Only unverified review candidates are accepted')
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open('x', encoding='utf-8') as stream:
        json.dump(record, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
