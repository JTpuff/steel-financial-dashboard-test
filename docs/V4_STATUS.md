# V4 delivery status (2026-12-22)

**Not production-ready.** Existing implementation has a functional static-dashboard codebase and pipeline scripts but has not met the requested 10-company scope or independent production verification.

| Category | Evidence available | Status |
|---|---|---|
| UI | Existing `index.html`, `app.js`, `styles.css` | Implemented previously; not re-tested in this change |
| Requested issuer universe | Existing `data/companies.json` has six of requested ten, four other issuers | Not implemented |
| Historical prices | 48,878 observations reported in previous pipeline result | Existing data, provenance and completeness not reverified |
| Financial statements | 168 records, 16 company-years reported by previous pipeline | Partial, zero verified company-years reported |
| PDF archive | 2 issuer PDFs, 2 unreviewed CNINFO PDFs reported | Partial, hashes not reverified |
| Discovery | 163 CNINFO links reported | Partial |
| Workflows | 12 YAML definitions found | Present, no live run verified this session |
| Tests | 15 files under tests; previous pipeline says pass | Not executed in this change |
| Deployment | Pages workflow exists | Live deployment not verified |

Historical report counts reflect the committed `PIPELINE_RESULT.json` dated 2026-12-22; counts are not guarantees of current or independently validated data. No existing dataset, archived report, script or workflow was removed by this change.
