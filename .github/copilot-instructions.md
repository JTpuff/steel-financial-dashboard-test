# Steel Financial Dashboard V4 autonomous agent instructions

Read `docs/V4_DELIVERY_BACKLOG.md` and the original requirements in PR #1 before changing code. Work on bounded tasks, make actual code changes and run tests, not just plans. Preserve all historical datasets, archived PDFs, existing working functionality and GitHub workflows. Do not overwrite `data/companies.json`, `data/prices.json`, `data/dashboard.json`, or original PDF files as part of a migration without a verified reversible backup and tests.

Target universe: Baoshan 600019.SH, Angang 000898.SZ, Valin 000932.SZ, Baotou 600010.SH, Shandong 600022.SH, HBIS 000709.SZ, Taiyuan Stainless 000825.SZ, Nanjing 600282.SH, Maanshan 600808.SH, Liuzhou 601003.SH. Years 2006–2025. Preserve legacy ArcelorMittal, China Oriental, Shougang and CITIC Special records separately.

For every task: (1) inspect code and real data, (2) implement, (3) run full Python, JavaScript, PDF and integrity checks, (4) fix failures, (5) document actual CI run URLs, coverage, limitations and remaining tasks. Never fabricate missing financial observations. PDF/OCR output is candidate-only until documented review; one verified observation does not establish complete verified annual statements. Do not merge or deploy production without user approval. When blocked, commit reversible work and record exact blocker and continuation instructions.
