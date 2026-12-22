from scripts.pdf_review_pipeline import build_candidates
from scripts.table_review import classify


def test_table_and_ocr_review_only():
    def inspect(path, company, url):
        return {'company': company, 'errors': [], 'pages': [{'page': 1, 'text': '合并利润表 单位：万元'}, {'page': 2, 'requires_ocr': True}]}
    def tables(path):
        return [{'page': 1, 'cells': [['项目', '2025年'], ['收入', '100']]}]
    def ocr(path, pages):
        assert pages == [2]
        return [{'page': 2, 'text': 'OCR', 'verification_status': 'candidate'}]
    result = build_candidates('synthetic.pdf', 'synthetic', 'https://<scrubbed-url-domain>', inspect, tables, classify, ocr)
    assert result['tables'][0]['hints']['scope_candidate'] == 'consolidated'
    assert result['tables'][0]['hints']['year_candidates'] == ['2025']
    assert result['ocr_pages'][0]['verification_status'] == 'candidate'


def test_corrupt_skips_extraction():
    result = build_candidates('bad.pdf', 'synthetic', 'url', lambda *a: {'errors': ['bad'], 'pages': []}, lambda *a: 1 / 0, classify)
    assert result['tables'] == [] and result['errors'] == ['bad']
