# V4 HBIS candidate evidence audit — 2026-12-23

Status: **Candidate only / not production-approved**. These are listed-issuer consolidated metrics of 河钢股份 (HBIS Co., 000709.SZ), not HBIS Group parent-company figures.

## Canonical ten-issuer V4 identity contract

The requested V4 target is `config/v4_target_companies.json`; keep the historical `data/companies.json` and any out-of-scope historical records byte-for-byte. The ten V4 IDs/tickers are: `baosteel/600019.SS`, `anggang/000898.SZ`, `valin/000932.SZ`, `baotou/600010.SS`, `shandong/600022.SS`, `hebei/000709.SZ`, `taiyuan/000825.SZ`, `nanjing/600282.SS`, `maanshan/600808.SS`, `liuzhou/601003.SS`. Six IDs overlap the legacy issuer list. The four V4 additions are `baotou`, `shandong`, `taiyuan`, `liuzhou`; the historical-only IDs `arcelormittal`, `china_oriental`, `shougang`, `citic_special` remain preserved. `.SS` is the Yahoo identifier for the SSE listing; `.SZ` is the Yahoo identifier for SZSE. Do not silently rewrite display/export security codes that use `.SH` for SSE.

## Report-to-value reconciliation

Original reports:

- FY2023: *河钢股份有限公司 2023 年年度报告*, https://static.cninfo.com.cn/finalpage/2024-04-27/1219869297.PDF, section **第二节 / 六、主要会计数据和财务指标**, `2023年` and `2023年末` columns.
- FY2024: *河钢股份有限公司 2024 年年度报告*, https://static.cninfo.com.cn/finalpage/2025-04-25/1223280456.PDF, same section, `2024年` and `2024年末` columns. Its `2023年` and `2023年末` comparative figures match the original FY2023 report for all four items below.

| Original statement item (amount in CNY yuan) | FY2023 | FY2024 | Semantic type |
|---|---:|---:|---|
| 营业收入 / revenue | 122,743,948,918.48 | 121,616,519,837.62 | Annual flow |
| 归属于上市公司股东的净利润 / net_profit_attributable_to_parent | 1,083,730,079.72 | 707,431,991.14 | Annual flow; NOT total net profit |
| 经营活动产生的现金流量净额 / operating_cash_flow_net | 11,213,085,443.28 | 9,678,206,759.05 | Annual flow; NOT EBITDA |
| 总资产 / total_assets | 266,517,210,934.59 | 269,103,744,306.53 | Year-end stock as of December 31 |

FY2023 report discloses prior-year restatement due to accounting-policy changes and a combination under common control. That prior-year disclosure **does not** authorize substituting a 2022 before-adjustment figure or treating a comparative year as an original report. FY2024 report states no retrospective adjustment to previous-year data and its FY2023 comparison reconciles to the original FY2023 figures above.

## Validation boundary

- The text of both original annual-report web resources was independently consulted and the eight numbers, unit, reporting period, and source-table labels agree. This is a **text-based amount reconciliation**, not an audit of physical pages.
- Direct PDF binary download was blocked (HTTP 403 in the execution environment). Therefore **PDF physical page number, PDF file SHA-256, visual table coordinates, and independent human sign-off were not established**. A web document line number is not a PDF page number. Keep `source_page: null`, `source_page_status: not_independently_checked`, and reviewer fields null.
- Preserve `data/v4_hbis_candidates_2023_2024.json` unchanged and isolated. Existing `data/v4_candidate_observations.json` (Baosteel) is also still candidate-only; do not deduplicate or add inferred totals across differing source sets.
- Keep `data/v4_verified_observations.json` unchanged (`[]` at audit). Nothing from these eight candidate observations is eligible for the Verified dashboard, export, trend or coverage view. The verified-only V4 UI must continue to show Unavailable for unsupported issuer-years.
- The new `scripts/audit_v4_candidate_readiness.py` is a **read-only fail-closed preflight**; it enforces target identity/ticker, stock/flow periods, currency/unit/scope, immutable source selection, unreviewed status and uniqueness. It **does not** independently verify the source document and cannot promote an observation. Once original PDF bytes/sha256/pages and human reviewer evidence are available, validate them separately using the existing manual review gate and run protected data-diff checks before considering a verified feed update.

## Delivery and regression evidence

PR #9 initial head `0779b2f1e82ec402ca0fa9403615925baa27b76b` had eight successful GitHub checks: `python-regression`, `frontend-tests`, `finance-tests`, `pdf-tests`, `preview`, `legacy-data`, `legacy-sources`, `legacy-pipeline` (2026-12-23). This is **not** proof of actual PDF byte-level page verification, deployment or review sign-off. After any new commit, re-check the new commit's checks; do not substitute an earlier green run. Production deployment and PR merge remain blocked pending accepted source provenance, review, and smoke testing.
