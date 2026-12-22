# V4 delivery status (2026-12-22)

**Not production-ready.** The requested ten-issuer universe is implemented in a separate V4 configuration and dashboard feed; no missing observation has been estimated or promoted to verified.

| Category | Evidence available | Status |
|---|---|---|
| Requested issuer universe | `config/v4_target_companies.json` contains exactly ten unique SSE/SZSE issuers | Implemented; legacy four-issuer list remains separate |
| Main dashboard | `app.js` merges the ten target IDs while retaining legacy records outside the selector | Implemented and syntax-smoke-tested |
| V4 coverage view | `v4.html`/`v4.js` render 200 issuer-year slots and only `verified` observations | Implemented; zero verified observations in repository |
| Observation integration | Append-only ledger/store and reviewed-candidate gate retain provenance | Implemented; independent reviewer evidence not supplied |
| Price integration | Target-universe Eastmoney/Yahoo fallback and dated issuer/market-share import are present | Implemented; live CNINFO blocker does not affect this |
| Financial integration | Existing 168-record history remains; no unverified values moved into the verified feed | Partial; actual company-wide annual statements remain unavailable |
| PDF extraction | Page text/table/OCR candidates, hash checks, page coordinates and reviewer-only quarantine | Implemented; OCR may remain unavailable; no issuer fact independently reviewed |
| Preservation | Legacy data, original PDFs and existing workflow definitions remain unchanged | Verified locally by clean Git diffs on `data/`, `reports/`, and `imports/` |
| Tests | 106 Python tests pass; 1 OCR-dependent test skipped; frontend and V4 UI smoke tests pass | Passing locally |
| Live CNINFO | DNS resolution failed for `www.cninfo.com.cn` for all ten issuers | Concrete blocker: no live discovery or PDF archive result |
| Deployment | Pages workflow exists | Staging and production deployment not run without approval |

The live CNINFO attempt changed only pipeline status briefly and was restored to the committed value; it produced no new records or PDFs. Historical report counts in `PIPELINE_RESULT.json` are retained as historical pipeline reports, not fresh verified coverage.
