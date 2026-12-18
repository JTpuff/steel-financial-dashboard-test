# V4.0 data acquisition repair record — 2026-12-18

## Exact baseline from the received latest candidate
- 10 companies configured; target fiscal years: 2006–2025 (200 company-years).
- Original ZIP held 50 metric records across 2024A, 2024Q4, 2025A, 2025Q3, 2025Q4, all ArcelorMittal. The verified additional annual-report import below has since increased this count to 120.
- Original coverage: 2/200 company-years with at least one disclosed numeric observation; independently verified 0/200. Current coverage after this delivery: 12/200, independently cross-verified 0/200.
- Daily price records: 0; actual PDF archives within this project: 0; downloaded FX observations: 0. User-held original PDFs were read only and were not redistributed.
- User's observed Actions: Financials `processed=40, changed_records=0`, Yahoo price 403 for all tickers, ECB combined-series 404, issuer-host PDF 403. An import with no changes is not a successful internet source fetch.

## Fixes implemented
1. `scripts/update_prices.py`: Yahoo hosts followed by SSE/SZSE Eastmoney historical unadjusted K-lines for eligible A shares, and Stooq EOD CSV for ArcelorMittal NYSE. Validates security, date, currency and positive closes. Currencies/listings not supported by a verified independent adapter (notably HKEX) stay missing. Stooq series is labeled `vendor_eod_adjustment_unspecified` and cannot feed the market cap calculation. No fabricated prices or automatic rewriting conflicting past closes.
2. `scripts/update_fx_ecb.py`: ECB combined API, independent official ECB CSV (90 days then historical), and ECB individual-series endpoints. Matching same-date USD/CNY EUR-cross rates only; does not claim CFETS parity. Existing FX remains on network failure.
3. `scripts/update_reports_sec.py`: enumerate SEC archived submission pages in addition to the `recent[]` window, subject to issuer identity and period checks. `download_reports.py`: when a PDF returns 403, annotate an already obtained verified same-period SEC or issuer HTML alternate link, never claim PDF archived. The archive workflow invokes SEC filing discovery before attempting the PDF; 403 remains a recorded error.
4. SEC financials and filing discovery require a contact-bearing `SEC_USER_AGENT` Actions secret; official-source, financials and report archive workflows pass it through. Financial Statement Update now attempts SEC independently of CSV imports. FX Rate Update can run automatically with no input to use ECB, or accept all three reviewed CFETS parameters manually.
5. Front-end market-cap validation now requires unadjusted EOD plus independently verified same-date issued share count. Price labels name the actual adjustment/source basis.
6. Deterministic fallback tests cover Yahoo 403, ECB 404, listing identity, missing observations, SEC historical pagination, and report HTML fallback.

## Verification performed
- Python: `PYTHONPATH=. pytest -q` — 55 passed. Fixtures are synthetic TEST DATA ONLY, never ingested as financial observations.
- JavaScript: `node --check app.js`; `node tests/test_frontend.mjs` — passed.
- Data schema and coverage: `python scripts/validate_data.py` — 0 errors; 0 financial identity anomalies; baseline 2/200 company-years; current 12/200 following newly recovered reports.
- GitHub YAML syntax: parsed all 9 workflows.
- Public endpoint reachability from this build environment remains HTTP 403 (sandbox policy); source fallback logic has been tested with recorded response shapes, NOT with successful live source retrieval.

## Explicit unresolved scope / authorization
- Real internet source requests and actual GitHub Actions on the user's test repository require an accessible external network / GitHub runner. No remote deployment or merge was performed, and original `jtpuff/steel-financial-dashboard` main could not be fetched from this sandbox (403). This is a repaired deployable candidate, not a certified live update.
- Report PDF files remain 0 until a legal accessible official PDF endpoint delivers valid bytes; no CAPTCHA/login bypass. Source listings cannot legitimately be counted as archived PDFs.
- 20-year annual financial data now cover 12/200 company-years (0 independently second-verified). SEC companyfacts covers a limited subset of metrics and one issuer; it does not magically generate data for all ten companies.
- Stooq/Eastmoney public sources can rate-limit or change schema. HKEX historical prices require a suitable licensed/official CSV or tested endpoint; source contract remains in `imports/prices/README.md`.
- CFETS parity is distinct from official ECB EUR-cross and still requires a citeable rate/source pair.
- No stock valuations are created without same-day independently verified outstanding shares.
- An end-user may need to set a genuine `SEC_USER_AGENT` contact email (do not use `your-email@example.com`) and upload this ZIP into a test repository. This cannot be performed on their behalf without GitHub write access. Do not overwrite the production repository without comparing the tree.

- Playwright/Chromium localhost UI smoke: PASS — 10 issuers; 21 dates; missing states; manual FX and source dialogs.

## Newly recovered annual statements from the user's existing files
- Examined actual user-held 2023 and 2024 ArcelorMittal annual 20-F PDFs and China Oriental 2019–2025 annual PDFs. The 2023 20-F itself includes FY2021–2023 comparison P&L rows. China Oriental 2019–2025 issuer PDF each supplies its fiscal P&L.
- Added `scripts/import_local_annual_statements.py` and the reproducible CSV `imports/financials/locally_verified_annual_reports_2019_2025.csv`. Five reported P&L lines for each available year: revenue, cost of sales, gross profit, operating income, profit attributable to parent. Preserves original RMB-thousand to RMB-million conversion for China Oriental and USD million for ArcelorMittal. All ten year-level transcriptions were cross-checked against actual PDF text; gross profit reconciles with revenue less cost of sales.
- Incremental annual-company coverage is now **12/200**: ArcelorMittal FY2021–2025 and China Oriental FY2019–2025; other 8 companies still have 0 years. This is a strictly wider data set, not completion of the 20-year target. 0/200 are second-source independently verified. 50 new reported P&L lines plus 20 calculated margin records (gross margin and operating margin) were appended, bringing reported+calculated dashboard observations to 120.
- All private user OneDrive file URLs and original report PDF binaries were excluded from the public-facing ZIP. Record source URL is the official issuer/stock exchange disclosure index and `source_document` gives exact original private annual-report file name/statement (index URL is not a direct PDF). PDF binaries used for checks remain in the user's OneDrive. This policy avoids publishing confidential shared-file links into a public GitHub Pages repository.
