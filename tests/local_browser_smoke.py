"""HTTP-served, headless-browser UI acceptance. Requires local Playwright Chromium."""
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
BROWSER='/opt/pw-browsers/chromium_headless_shell-1228/chrome-headless-shell-linux64/chrome-headless-shell'

@contextmanager
def server():
    handler=partial(SimpleHTTPRequestHandler,directory=str(ROOT))
    httpd=ThreadingHTTPServer(('127.0.0.1',0),handler)
    t=Thread(target=httpd.serve_forever,daemon=True);t.start()
    try:yield f'http://127.0.0.1:{httpd.server_port}/'
    finally:httpd.shutdown();httpd.server_close();t.join()

with server() as address, sync_playwright() as pw:
    browser=pw.chromium.launch(headless=True, executable_path=BROWSER,args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1440,'height':1000})
    errors=[]
    page.on('pageerror', lambda error:errors.append(str(error)))
    page.goto(address,wait_until='networkidle')
    assert page.locator('#company option').count()==10
    assert page.locator('#period option').count()==21
    assert page.locator('#coverage-cards').inner_text().find('2')!=-1
    assert '61,352' in page.locator('#profit-cards').inner_text()
    assert '6,541' in page.locator('#profit-matrix').inner_text()
    assert page.locator('#source-pill').inner_text()=='REFERENCE / PENDING'
    page.locator('#company').select_option('baosteel')
    assert 'Unavailable' in page.locator('#profit-cards').inner_text()
    page.locator('#company').select_option('arcelormittal')
    page.locator('#model-toggle').check()
    assert page.locator('#model-toggle').is_checked()
    page.locator('#currency').select_option('CNY')
    assert 'FX unavailable' in page.locator('#fx-disclaimer').inner_text()
    page.locator('#manual-fx').fill('7.2')
    assert 'Display conversion uses' in page.locator('#fx-disclaimer').inner_text()
    page.locator('[data-detail="ebitda"]').first.click()
    assert page.locator('#metric-dialog').is_visible()
    assert 'Original disclosure' in page.locator('#dialog-content').inner_text()
    page.locator('#metric-dialog .close').click()
    assert not errors, errors
    page.screenshot(path=str(ROOT/'local_browser_qa.png'),full_page=True)
    browser.close()
    print('Browser acceptance: 10 issuers; 21 dates; issuer facts; missing states; model opt-in; FX; source details; no JS errors')
