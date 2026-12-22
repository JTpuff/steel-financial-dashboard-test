# Steel Financial Dashboard V4 delivery backlog

Status: INCOMPLETE. This is a continuation plan, not production acceptance.

## Repository baseline (2026-12-22, main f8ed45ff)

Existing static dashboard: `index.html`, `app.js`, `styles.css`; existing Python financial models, source importers, CNINFO discovery/archive scripts, SEC and ECB adapters, validation scripts, 15 Python/JS test files, and 12 GitHub Actions workflow definitions. Preserve all. Existing company universe differs from the requested universe: ArcelorMittal, China Oriental, Shougang and CITIC Special Steel currently appear, while Baotou, Shandong, Taiyuan Stainless and Liuzhou are absent. Do not silently replace IDs or delete their historical records.

Last committed `PIPELINE_RESULT.json` reports 48,878 price observations, 168 financial records, 2 issuer PDFs, 163 discovered CNINFO links, 2 unreviewed CNINFO PDFs, 16 company-years with financial records, **zero verified company-years**. These are historical pipeline-reported values, NOT a fresh independent inventory or production verification. Confirm against current files and hashes before migration. `data/prices.json` is ~22.6 MB; `data/fx_history.json` ~510 KB. `data/model_reference.json` and `data/segment_model_reference.json` are unverified analyst references, not issuer facts.

## P0: preservation and scope migration
- [ ] Generate a machine-readable recursive manifest of every tracked data/PDF file with byte size, SHA-256, record count, issuer/year coverage, verification classification and source. Store baseline outside mutable output and verify after every update.
- [ ] Protect main, create backup tag/branch at baseline commit, run migration only on copy, test rollback by restoring original hashes.
- [ ] Add the four missing requested A-share issuers with correct exchange tickers; maintain separate `legacy` coverage for four displaced issuers without deleting records. Reconcile company IDs across dashboard, prices, statements, reports, segments and tests. Assert exactly the requested ten in the primary selector.

## P1: immutable source and observation architecture
- [ ] Introduce versioned schema for raw requests, original documents, extracted candidates, independently verified observations, derived metrics and presentation snapshots. Each observation needs company/security, fiscal start/end, period type (annual, standalone quarter, YTD), scope, accounting standard, currency, original unit, original/restated version, source document/page, extraction method, review actor/time, retrieval time and lineage.
- [ ] Enforce uniqueness by source+fact+revision; append revisions, never overwrite approved values; atomic staged updates and rollback on failed validation.
- [ ] Keep unverified reference data opt-in and visually separate; no missing-to-zero conversions.

## P2: market data
- [ ] Build A-share historical daily raw/adjusted price and volume adapters with source timestamp, retries, rate limiting, pagination and trading calendar checks. Verify adjustment factors and corporate actions independently.
- [ ] Ingest dated, security-specific actual outstanding share counts; only calculate market cap when price and share count align. Add dated FX source and quote convention.
- [ ] Calculate P/E, P/B, EV/EBITDA and EV/Revenue only with same-date, same-scope compatible earnings, equity, debt, cash, minority interests and units; record missing dependencies explicitly.

## P3: disclosures and extraction
- [ ] Discover CNINFO/SSE/SZSE issuer announcements for all ten companies and FY2006-2025, including amended annual and quarterly reports. Preserve original URL, announcement ID, issuer ID, publication date and version.
- [ ] Download with retries, byte limits, PDF signature/trailer validation and SHA-256 dedupe. Preserve all originals; never substitute HTML for PDF.
- [ ] Extract tables with page coordinates, OCR fallback for scans, year-column/scope/unit detection, reconciliation checks and candidate-only quarantine. Add reviewer approval UI/process before publication.
- [ ] Populate financial statements and segments using actual disclosures, with explicit unavailable gaps and original/restated revisions.

## P4: calculation and UI
- [ ] Document audited formula dictionary for EBITDA, ROCE, ROE, net debt, working capital, capex and cash flow, plus financial-period comparability rules. Do not claim ArcelorMittal workbook equivalence without reviewing reference.
- [ ] Implement professional responsive views for 10 issuers, annual/quarterly financial statements, peer comparison, price, valuation, source drilldown and data quality. Verify keyboard and mobile interactions.

## P5: automation and acceptance
- [ ] Isolate GitHub Actions by source; schedule prices/FX daily and disclosures weekly; provide manual rerun, failure artifacts, idempotence and least-privilege permissions. Avoid concurrent writes to JSON files.
- [ ] Run offline unit/property tests; integration tests on licensed real historical documents; source connectivity tests; PDF hash/corruption tests; end-to-end browser tests; workflow YAML validation; full data migration/rollback tests.
- [ ] Deploy staging Pages, verify HTTP/assets/browser, then production only after review. Report per-company/year verified coverage, PDF count, financial observation count, test run IDs, Actions run URLs and deployment URL.

## Acceptance gate
No claim of complete or production-ready until every module has passing checks, source provenance is independently verified, requested 10-company coverage is implemented, archived assets are integrity-checked, all workflows have successful real runs and deployed dashboard is smoke-tested. Missing public disclosures must remain marked unavailable, not fabricated.

## Continuation instruction for next engineering agent
Start from branch `feat/v4-data-integrity-foundation`, compare to `main`, preserve `data/` and `reports/` byte-for-byte, complete P0 and P1 before changing company selectors or ingestion logic. Commit implementation and tests in small reversible steps, publish a draft PR, and maintain a factual evidence-based completion matrix. Never treat this backlog itself as implementation.
