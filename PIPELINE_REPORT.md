# Full Pipeline 综合报告

- Started (UTC): 2026-12-22T06:50:50+00:00
- Finished (UTC): 2026-12-22T06:51:56+00:00
- Mode: `full`
- Overall: **PASS**
- Data commit safety gates: **PASS** (source failures are still recorded)
- `no_new_data` means the adapter ran successfully but did not add records; it does not mean fresh prices or facts were obtained.
- `skipped_no_eligible_links` means CNINFO had no eligible PDF to archive. It is not a successful download.
- SEC/CNINFO source links and parsed data are not independently verified financial figures.

## Step results

| Stage | Outcome | Exit | Processed | Changed records |
|---|---|---:|---:|---:|
| Baseline data validation | `no_new_data` | 0 | 168 | 0 |
| Daily prices | `no_new_data` | 0 | 10 | 0 |
| ECB EUR-cross FX | `no_new_data` | 0 | 1203 | 0 |
| Local financial CSV | `no_new_data` | 0 | 90 | 0 |
| SEC financial companyfacts | `no_new_data` | 0 | 54 | 0 |
| CNINFO annual discovery | `passed` | 0 | 424 | 163 |
| CNINFO PDF review archive | `passed` | 0 | 2 | 2 |
| SEC annual filing index | `no_new_data` | 0 | 21 | 0 |
| Issuer report PDF archive | `no_new_data` | 0 | 2 | 0 |
| Final data coverage/validation | `no_new_data` | 0 | 168 | 0 |
| Python compilation | `passed` | 0 | 0 | 0 |
| Python regression suite | `passed` | 0 | 0 | 0 |
| JavaScript syntax | `passed` | 0 | 0 | 0 |
| Frontend regression suite | `passed` | 0 | 0 | 0 |

## Before / after data counts

| Metric | Before | After | Delta |
|---|---:|---:|---:|
| price_observations | 48878 | 48878 | 0 |
| financial_records | 168 | 168 | 0 |
| issuer_pdfs | 2 | 2 | 0 |
| cninfo_discovered_links | 0 | 163 | 163 |
| cninfo_unreviewed_pdfs | 0 | 2 | 2 |
| actual_company_years | 16 | 16 | 0 |
| verified_company_years | 0 | 0 | 0 |
| target_company_years | 200 | 200 | 0 |
| validation_errors | 0 | 0 | 0 |

## Failures / missing inputs

No pipeline step failures reported. Check source changed counts and verification coverage before declaring data completeness.

Source status: `data/update_status.json`; coverage: `data/data_coverage.json`. GitHub run artifacts also include `PIPELINE_RESULT.json`.

