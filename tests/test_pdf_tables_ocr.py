"""Tests use synthetic PDFs only; no synthetic observations enter production."""
import tempfile
from pathlib import Path
import pytest
from reportlab.pdfgen import canvas
from scripts.pdf_tables_ocr import table_candidates, ocr_pages


def make_pdf(path):
    c = canvas.Canvas(str(path))
    c.drawString(72, 750, 'Synthetic financial statement table')
    for x in (72, 200, 340):
        c.line(x, 680, x, 730)
    for y in (680, 705, 730):
        c.line(72, y, 340, y)
    c.drawString(80, 712, 'Metric')
    c.drawString(210, 712, '2025')
    c.drawString(80, 690, 'Revenue')
    c.drawString(210, 690, '100')
    c.save()


def test_table_candidates_are_unverified():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / 'synthetic.pdf'
        make_pdf(path)
        rows = table_candidates(path)
        assert rows
        assert all(r['verification_status'] == 'candidate' and r['review_required'] for r in rows)
        assert any('Revenue' in str(r['cells']) for r in rows)


def test_ocr_rejects_invalid_page_before_processing():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / 'synthetic.pdf'
        make_pdf(path)
        try:
            ocr_pages(path, [0], language='eng')
        except RuntimeError as exc:
            assert 'Tesseract' in str(exc)
        except ValueError as exc:
            assert 'page number' in str(exc)


def test_ocr_english_smoke_when_available():
    import shutil
    if not shutil.which('tesseract'):
        pytest.skip('Tesseract unavailable')
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / 'synthetic.pdf'
        make_pdf(path)
        result = ocr_pages(path, [1], language='eng')
        assert len(result) == 1
        assert result[0]['verification_status'] == 'candidate'
        assert result[0]['extraction_method'] == 'tesseract_ocr'
