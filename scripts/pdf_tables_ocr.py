"""Extract review-only table candidates and OCR text from financial-report PDFs.

No values are mapped to financial metrics or published as verified facts.
Optional dependencies: pdfplumber, pymupdf, pytesseract, Pillow; system tesseract.
"""
import io
import shutil
from pathlib import Path


def table_candidates(pdf_path, max_pages=500):
    """Return page-indexed raw cells with no inferred fiscal year/unit/scope."""
    import pdfplumber
    results = []
    with pdfplumber.open(str(pdf_path)) as pdf:
        for index, page in enumerate(pdf.pages[:max_pages], start=1):
            tables = page.find_tables() if hasattr(page, 'find_tables') else []
            extracted = page.extract_tables() or []
            for table_index, table in enumerate(extracted, start=1):
                if not table:
                    continue
                bbox = list(tables[table_index - 1].bbox) if table_index <= len(tables) else None
                results.append({'page': index, 'table_index': table_index,
                                'cells': [[cell if cell is not None else None for cell in row]
                                          for row in table],
                                'bbox': bbox,
                                'verification_status': 'candidate',
                                'review_required': True,
                                'extraction_method': 'pdfplumber'})
    return results


def ocr_pages(pdf_path, page_numbers, language='chi_sim+eng', dpi=200):
    """OCR only specified 1-based pages; fail closed if OCR is unavailable."""
    if not shutil.which('tesseract'):
        raise RuntimeError('Tesseract executable not installed')
    import fitz
    import pytesseract
    from PIL import Image
    results = []
    with fitz.open(str(pdf_path)) as pdf:
        for page_number in page_numbers:
            if not isinstance(page_number, int) or isinstance(page_number, bool) or not 1 <= page_number <= len(pdf):
                raise ValueError('Invalid 1-based PDF page number')
            page = pdf[page_number - 1]
            pix = page.get_pixmap(matrix=fitz.Matrix(dpi / 72, dpi / 72), alpha=False)
            image = Image.open(io.BytesIO(pix.tobytes('png')))
            text = pytesseract.image_to_string(image, lang=language)
            results.append({'page': page_number, 'text': text,
                            'extraction_method': 'tesseract_ocr',
                            'verification_status': 'candidate', 'review_required': True})
    return results
