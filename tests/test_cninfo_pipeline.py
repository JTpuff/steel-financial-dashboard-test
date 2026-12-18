"""Contract tests use synthetic CNINFO payloads, never fabricated published data."""
from datetime import date
from io import BytesIO
import sys
from pathlib import Path
from unittest.mock import Mock
import pytest
from pypdf import PdfWriter
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.discover_cninfo_annual import exchange, parse_annual, resolve_org, pages
from scripts.archive_cninfo_reports import trusted_link, fetch_pdf

BAO = {'id': 'baosteel', 'ticker': '600019', 'market': 'SSE'}
VALIN = {'id': 'valin', 'ticker': '000932', 'market': 'SZSE'}
URL = 'https://static.cninfo.com.cn/finalpage/2026-03-31/1234567890.PDF'


def payload(title='2025年年度报告', company='600019', relative='finalpage/2026-03-31/1234567890.PDF'):
    return {'secCode': company, 'announcementTitle': title,
            'announcementTime': 1774915200000, 'adjunctUrl': relative}


def test_issuer_exchange_and_annual_document_filters():
    assert exchange(BAO) == 'sse'
    assert exchange(VALIN) == 'szse'
    with pytest.raises(ValueError): exchange({**BAO,'market':'SZSE'})
    items = [payload(), payload('2025年年度报告摘要'), payload('2025年年度报告（更正公告）'),
             payload('2025年年度报告', '000932'), payload('2025年年度报告',relative='../../bad.pdf'),
             payload('2027年年度报告'), payload('2025年半年度报告')]
    rows = parse_annual(items, BAO, date(2026, 12, 18))
    assert len(rows) == 1
    r = rows[0]
    assert r['period'] == '2025A' and r['source_url'] == URL
    assert r['verification_status'] == 'discovered'
    assert r['download_status'] == 'discovered_unreviewed'
    assert trusted_link(r)
    assert not trusted_link({**r,'verification_status':'validated'})
    assert not trusted_link({**r,'source_url':'https://thirdparty.example/bad.pdf'})


def test_issuer_org_id_matches_exact_stock():
    session = Mock()
    session.get.return_value.json.return_value = {'stockList':[
        {'code':'600020','orgId':'gssh0600020'},
        {'code':'600019','orgId':'gssh0600019'}]}
    assert resolve_org(session,BAO) == 'gssh0600019'
    session.get.assert_called_once()
    session.get.return_value.json.return_value = {'stockList':[]}
    session.post.return_value.json.return_value = [{'code':'600019'}]
    with pytest.raises(ValueError):resolve_org(session,BAO)


def test_pagination_uses_server_totalpages_and_real_issuer_code():
    session = Mock()
    response = session.post.return_value
    response.json.return_value = {'announcements':[payload()], 'totalpages':1}
    blocks = list(pages(session, BAO, 'gssh0600019', 2025, 2025))
    assert len(blocks) == 1
    args = session.post.call_args.kwargs['data']
    assert args['stock'] == '600019,gssh0600019'
    assert args['column'] == 'sse'


def test_archive_requires_real_pdf_and_official_domain():
    bad = Mock()
    bad.get.return_value.url = 'https://evil.example/hijack.pdf'
    bad.get.return_value.iter_content.return_value = [b'not PDF']
    with pytest.raises(ValueError): fetch_pdf(bad, URL)
    w = PdfWriter()
    for _ in range(5): w.add_blank_page(width=595,height=842)
    w.add_metadata({'/Title':'Synthetic PDF in test suite', '/Subject':'Test only '*200})
    out=BytesIO(); w.write(out)
    good=Mock()
    good.get.return_value.url = URL
    good.get.return_value.iter_content.return_value = [out.getvalue()]
    assert fetch_pdf(good,URL).startswith(b'%PDF-')
