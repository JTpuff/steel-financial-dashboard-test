# Steel Financial Dashboard V4.0: implementation and continuation

Status: **partial implementation; not production verified**. Baseline rollback commit: `f8ed45ffabe7f4146eb66071674991f09a30eb75`. Do not delete legacy datasets, PDFs, scripts or workflows. New target universe is staged in `config/v4_target_companies.json`; the legacy company list is deliberately untouched.

## Baseline evidence
`PIPELINE_RESULT.json` reports 48,878 price observations, 168 financial records, 2 archived PDFs, 163 CNINFO links, 16 company-years with records and 0 independently verified company-years. These figures describe the **legacy** company universe, not the newly requested ten companies. Recalculate all coverage after migration. Pipeline success is not production verification.

## P0 preservation and migration
- [x] Establish baseline rollback SHA and target company configuration.
- [x] Add read-only SHA-256 file inventory (`python scripts/audit_v4_repository.py`) and tests.
- [ ] Execute audit in a complete checkout and retain reviewed inventory as a CI artifact.
- [ ] Implement additive company-ID migration preserving four legacy issuers separately; never replace existing history with empty new-universe files.

## P1 financial and market data
- [ ] Implement immutable raw, candidate, reviewed, verified, calculated and presentation layers; retain per-observation source, timestamp, period, unit, scope and revision.
- [ ] Collect issuer/stock exchange sourced shares outstanding, corporate actions, adjusted/unadjusted daily prices and FX by date; prohibit unsupported market cap.
- [ ] Ingest annual and quarterly statements for 2006-2025, distinguishing YTD, discrete quarter, restated and parent/consolidated values.
- [ ] Implement and independently test valuation and financial calculation dependencies, including EBITDA, ROCE, FCF, EV/EBITDA and EV/Revenue; mark analyst-model alignment provisional until reviewed.

## P2 CNINFO documents
- [ ] Download original issuer PDFs with hash/deduplication, retries, archive manifest and integrity validation.
- [ ] Add page-level table/text extraction and optional OCR; detect current/prior columns, unit and statement scope.
- [ ] Build human review queue; never automatically promote uncertain extracted data.

## P3 dashboard, automation, QA
- [ ] Switch visible dashboard to requested ten-company universe while preserving legacy archived records.
- [ ] Build statements, peers, segments, valuations, charts and transparent data-quality indicators.
- [ ] Configure isolated scheduled jobs, retries, failure reporting, immutable verified-data safeguards and Pages deployment.
- [ ] Run Python, JavaScript, browser, real-source integration, regression and data-preservation tests.
- [ ] Publish per-company/year coverage, archived PDF count, verified observation count, Actions status, deployment URL, and precise limitations.

## Agent continuation
Checkout `feat/v4-data-integrity-foundation`. Run `python scripts/audit_v4_repository.py > v4_inventory.json`, `python -m pytest -q`, `node --check app.js`, and `node tests/test_frontend.mjs`. Keep the inventory outside production data. Complete P0 migration, then P1, P2, P3 in tested commits. Do not interpret an unexecuted test as passing. Preserve source hashes and verified records. Open follow-up PRs only with explicit integration order. Human approval required before merge/deployment.
