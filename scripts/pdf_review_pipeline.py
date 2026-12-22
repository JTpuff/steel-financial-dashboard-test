"""Review-only orchestration for page-indexed PDF extraction."""
from pathlib import Path
from scripts.pdf_candidate_extraction import inspect_pdf
from scripts.pdf_tables_ocr import table_candidates, ocr_pages
from scripts.table_review import classify


def build_candidates(pdf_path, company, source_url, inspect=inspect_pdf,
                     extract_tables=table_candidates, classify_table=classify, ocr=ocr_pages):
    meta = inspect(Path(pdf_path), company, source_url)
    meta['tables'] = []
    meta['ocr_pages'] = []
    if meta['errors']:
        return meta
    tables = extract_tables(pdf_path)
    page_text = {p['page']: p.get('text', '') for p in meta['pages']}
    for table in tables:
        hint = classify_table(table['cells'], page_text.get(table['page'], ''))
        meta['tables'].append({**table, 'hints': {k: hint[k] for k in ('year_candidates','unit_candidate','scope_candidate')}, 'review_required': True})
    if ocr:
        blank = [p['page'] for p in meta['pages'] if p.get('requires_ocr')]
        if blank:
            meta['ocr_pages'] = ocr(pdf_path, blank)
    return meta
