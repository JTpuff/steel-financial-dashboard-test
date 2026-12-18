import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.download_reports import validate_pdf
from pypdf import PdfWriter
from io import BytesIO
from scripts.common import load

def test_pdf_magic_and_eof():
    pdf=BytesIO();writer=PdfWriter();writer.add_blank_page(width=595,height=842);writer.add_blank_page(width=595,height=842);writer.add_blank_page(width=595,height=842);writer.add_blank_page(width=595,height=842);writer.add_blank_page(width=595,height=842);writer.add_metadata({'/Title':'Report integrity test', '/Description':'A genuine PDF containing source evidence.'*50});writer.write(pdf)
    assert validate_pdf(pdf.getvalue())
    assert not validate_pdf(b'<html>'+b'x'*4000)
    assert not validate_pdf(b'%PDF-1.7'+b'x'*4000)

def test_no_fake_reports():
    reports=load('reports_index.json')['records']
    assert all(r['source_url'].startswith('https://') for r in reports)
    assert all(r.get('download_status')!='downloaded' or r.get('sha256') for r in reports)
    assert not any(r.get('archive_path') for r in reports if r.get('download_status')=='linked_pdf_not_archived')
