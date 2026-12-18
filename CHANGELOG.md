# Changelog

## V4.0 continued — 2026-12-17

- Preserved the existing V4 single-page project, 10 issuers, 20-year target, formulas and separately labelled 726/504 model-only reference observations.
- Added an **issuer-published 4Q25 earnings-release CSV**: 2024 and 2025 full-year group financial highlights plus 2024Q4, 2025Q3 and 2025Q4. Added original PDF URL and annual-report source link. All facts remain labelled `parsed`, not independently cross-checked.
- Added conservative SEC 20-F XBRL and issuer accession-index discovery adapters, and official ECB EUR-cross daily FX history adapter (distinguishes ECB-derived USD/CNY from CFETS official USD/CNY parity); no guessed/filled data on network failure.
- Improved historical source preservation, report link vs PDF archive state, price revision warnings, data coverage, safe company/period matching and market-cap share count gates.
- Added separate official-source GitHub Actions workflow with diagnostic status logs; aligned data mutation workflow concurrency; added source contract tests and real local browser smoke scenario.
- Explicitly recorded live endpoint failures, retained previous values, and left existing GitHub Pages website unchanged.

## Earlier V4 baseline

Inherited V4.0 new-repository project with 26 Python tests and 6 workflow definitions.


## V4.0 continuation — 2026-12-17
- Added `scripts/import_prices.py`, source-constrained CSV price and dated issued-share counts, and provenance templates (empty by design).
- Added Yahoo dual-host fallback; failed price requests preserve prior observations and do not become fabricated data.
- Added `scripts/discover_reports.py`: regulator → issuer IR → issuer website discovery, separated into unreviewed queue.
- Updated PDF download validation using `pypdf` structural checks, SHA-256 integrity, size cap, valid HTTPS redirects and restored local archive evidence.
- Added ECB single-series retry, official cross-rate caution, source-status/coverage checks and separate new GitHub Actions triggers.
- Preserved all existing financial records, model reference snapshots, and verified source report links.
- Added source/financial-model/workflow regression tests; prevented historical market cap from using a later dated share count.
- GitHub online deployment and Actions verification blocked by network policy; never claimed success.

## 2026-12-18 | External-source repair candidate
- Independent Yahoo → Eastmoney/Stooq per-listing EOD price adapters; preserves historical data and distinguishes ambiguous vendor adjustment basis.
- ECB official static reference CSV fallback for invalid/unavailable EXR combined series; scheduled automated FX workflow.
- SEC archived 20-F submissions pagination, real SEC_USER_AGENT contact requirement, and same-period regulator HTML report fallback for inaccessible issuer PDFs.
- Financial workflow tries SEC XBRL source after CSV import; hard-fails accurately on source problems following persisted diagnostics.
- Market cap only from raw unadjusted close plus same-date independently verified actual issued shares.
- 10 new automated regression cases; coverage unchanged until real external financial facts are acquired. See FIX_REPORT_2026-12-18.md.

## 2026-12-18 | Recover historical income statement data from provided annual reports
- Source-backed transcription of FY2021–2023 ArcelorMittal and FY2019–2025 China Oriental annual consolidated P&Ls; 50 input facts plus 20 calculated gross margin metrics.
- Coverage raised from 2/200 to 12/200 reported company-years, still 0/200 second-source independently verified.
- References use public issuer/HKEX landing pages + precise original report filename; do not disclose private OneDrive URLs or copy original private PDFs into GitHub artifacts.
