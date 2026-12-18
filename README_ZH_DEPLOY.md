# V4.0 中文部署与数据更新指南

## 范围和交付状态

本版继承原有 V4 新仓库工程，增加官方来源数据的增量接入；保留模型参考（未逐项核实）、所有已知记录和缺失提示。请先把本包部署在**测试仓库 / staging 分支**，比对页面和指标后再决定是否合并到现有 `jtpuff/steel-financial-dashboard`。不能把此 ZIP 当成 GitHub 上现有 main 的无冲突补丁；现有 main 在本环境无法读取。

## 部署步骤

1. 解压 ZIP，将 ZIP 内项目根目录所有文件提交到全新的空白 GitHub Repository 的 `main`；保留 `.github/workflows/`、`.nojekyll`、`data/`、`imports/`，不要只上传首页。
2. GitHub `Settings → Pages → Source` 选择 **GitHub Actions**。`Settings → Actions → General` 为后续定时数据更新配置需要的仓库写权限；首次可仅运行只读部署。
3. `Actions → GitHub Pages Deployment → Run workflow`。查看部署 Job 的 Pages URL，访问首页并检查数据、报告超链接和汇率说明。
4. `Actions → Data Validation`，再运行 `Official Source Incremental Update`。每次查看 `data/update_status.json` 和 `data/data_coverage.json`：脚本绿灯不能替代 `changed_records` 和 source URL 校验。
5. 价格每日、财务 CSV 每周、报告清单每周、FX 官方交叉汇率每周内工作日自动更新。网络失败仅记录状态，旧值留存。发布后需查看每个 Workflow 的日志和数据 diff，不能只看状态是绿色。
6. 本地：`python3 -m pip install -r requirements.txt && PYTHONPATH=. pytest -q && node tests/test_frontend.mjs && python3 scripts/validate_data.py && python3 -m http.server 8000`。访问 `http://localhost:8000/`。需要 Chromium 的本地浏览器测试：`python3 tests/local_browser_smoke.py`，本脚本默认路径仅针对本交付沙盒，换机器需调整 `BROWSER` 常量。

## 真实财务源导入

- 已有官方 ArcelorMittal 2025/2024 公告表摘录：`imports/financials/arcelormittal_fy2025_release.csv`，包括来源 PDF、披露日、IFRS 集团口径。不要将其中 2024 比较数误写为 2024 新公告；原文件发布日期为 2026-02-05。
- `python3 scripts/update_financials.py` 导入上述财务行并派生有完整来源的比率。新增 CSV 请使用同样表头；原单位、上市主体、日期、净现金流正负方向必须与原文一致；没有原文证据的字段留空而不是 0。
- `python3 scripts/update_sec_financials.py` 尝试 SEC 20-F 公司事实映射（只支持有限概念）；`python3 scripts/update_reports_sec.py` 从 SEC 官方 submissions 查找 20-F 索引 HTML；`python3 scripts/download_reports.py` 仅对手工核实过的原始 URL 尝试下载 PDF。
- `python3 scripts/update_fx_ecb.py` 尝试取得 ECB 同日美元/人民币/港币对 EUR 参考报价，算 CNY/USD 与 CNY/HKD 交叉价。此源不是 CFETS 官方人民币中间价；如需央行中间价，仍需要 `python3 scripts/update_fx.py --rate ... --date ... --source-url ...` 的人工可核实输入。
- 模型参考只有用户开启未核实模型数据开关才展示，不能计作财务披露来源。

## 验收与旧文件清理

详见 `VALIDATION_REPORT.md`、`DATA_COVERAGE_REPORT.md`。旧项目目录不能安全自动删除：GitHub 原仓库不可读，旧文件清理清单**待比对 main tree**。不要删除原仓库已有历史数据文件。


## 本轮继续开发：股价、股本与 PDF 官方源备用

- 自动价格来源：`scripts/update_prices.py` 会独立尝试 Yahoo `query1` 和 `query2` 公开图表主机，来源失败在 `data/update_status.json` 标记失败，不删除旧价格记录。线上可能有 403/限流；无法据此声称完成 20 年股价下载。
- 交易所或发行人可追溯 CSV 备用：将年度或日度真实历史价格 CSV 放入 `imports/prices/`，股数证据放入 `imports/shares/`。见各目录 README；运行 `python scripts/import_prices.py`，然后 `python scripts/validate_data.py`。两类 CSV 不包含演示假数据。股票拆分/回购期间的历史市值必须有对应日期的股本核实，**不能用最近股数倒推**。如股数只有季度末，请保留季度末记录；其它日期的市值仍显示 Unavailable。
- 财报索引发现：`python scripts/discover_reports.py` 依次探测监管官网、公司 IR、公司官网，并将候选链接放在 `data/discovered_reports.json`。发现不等于核实。请先核对报告年度、公告日、上市主体、URL 等，再将已确认链接及日期手工列入 `data/report_candidates.json`。`python scripts/download_reports.py` 会下载已核实 PDF URL，检查 PDF 结构和摘要，并在 `reports/{company}/` 留存。网页原文单独标注 HTML，不能冒充 PDF。
- FX：`scripts/update_fx_ecb.py` 在 ECB 合并接口失败时，尝试每币种的官方单独接口，仅以同日 EUR 交叉汇率计算 CNY/USD、CNY/HKD，**并非 CFETS 中间价**。如要 CFETS 正式中间价，需提供已独立核对的数值和官网 URL 给 `scripts/update_fx.py`。
- 工作流包含 `Official Report Link Discovery`、`Import Sourced Price and Share CSV`。收集 `data/update_status.json`、`data/data_coverage.json`，且失败情况下最终 Workflow 结果会如实失败（归档诊断后执行健康检查）。新工作流仅在测试仓库部署后可验证。

## GitHub Actions 真实线上验证方法

本交付环境访问 `github.com`、GitHub Pages、SEC、Yahoo、ECB 和发行人 PDF 均收到 403，**未能取得任一 Actions 运行记录，也未执行远端部署**。完成测试仓库部署后运行：

```bash
gh auth status
gh run list -R YOUR_OWNER/YOUR_REPOSITORY --json databaseId,workflowName,headBranch,event,conclusion,status,createdAt,url --limit 100 > action_runs.json
python scripts/generate_action_health_report.py --runs action_runs.json
```

随后逐个查看 Workflow 日志、`data/update_status.json` 中的 `changed_records`，以及相应 `data` 文件的 Git commit diff。只有“绿色”而没有新增数据时，应报告为任务执行但覆盖率未改善。

## 注意 GitHub 旧文件清理与合并

由于原仓库 main 未能读取，**不提供猜测性的删库列表**。先在临时仓库/分支部署并比较 `git diff --name-status`，核对旧 `data/` 中已核实财务数据和 PDF 是否未被替换；之后才分文件合并。只可删除经确认无引用的重复产物或临时日志。不要将本包强制推送覆盖原 main。

## 2026-12-18 抓取修复版：与最新交付文件匹配的操作

本版增加 `FIX_REPORT_2026-12-18.md`，不能宣称线上所有抓取已成功。最新工作流实际名称及对应 Python：

| Actions 中的名称 | 脚本 | 运行意图 |
| --- | --- | --- |
| Data Validation | `scripts/validate_data.py` | 先验证原有数据结构 |
| Financial Statement Update | `scripts/update_financials.py`、`scripts/update_sec_financials.py` | 本地真实 CSV + SEC 增量核实资料 |
| Daily Price Update | `scripts/import_prices.py`、`scripts/update_prices.py` | Yahoo 失败后尝试 A 股 Eastmoney / 美股 Stooq |
| FX Rate Update | `scripts/update_fx_ecb.py` 或 `scripts/update_fx.py` | **不填写参数**可自动取 ECB；全部三项填写可录入已核实 CFETS 中间价 |
| Financial Report Archive | `scripts/update_reports_sec.py`、`scripts/download_reports.py` | SEC 索引 HTML 备用及合法 PDF 下载 |
| Official Source Incremental Update | `scripts/update_sec_financials.py`、`scripts/update_reports_sec.py`、`scripts/update_fx_ecb.py` | 官方财务/年报索引/汇率更新 |
| Official Report Link Discovery | `scripts/discover_reports.py` | 仅发现待核实的链接 |
| Import Sourced Price and Share CSV | `scripts/import_prices.py` | 来源可追踪的价格和股数导入 |
| GitHub Pages Deployment | `pages.yml` | 发布测试页面 |

在 `Settings → Secrets and variables → Actions → New repository secret` 添加 `SEC_USER_AGENT`，内容示例：`SteelDashboard/4.1 contact: you@your-company.example`。必须替换为自己可接收联络的有效邮箱；不得上传至版本库。若无有效邮箱，SEC 适配器会明确失败，其它来源不受影响。

请将本项目目录中的**内容及目录树**放到独立测试仓库（不用覆盖旧生产库），然后依次运行 `Data Validation` → `FX Rate Update`（参数留空）→ `Daily Price Update` → `Financial Report Archive` → `Financial Statement Update`。任何红色运行请在 `data/update_status.json` 查看来源错误；任何绿色运行仍须查看 `changed_records` 及数据文件是否真的新增记录。特别注意：`Daily Price Update` 可能仅对 9 个 A 股/NYSE 中的部分返回数据，对 HKEX 仍可能缺失。

本地命令：`python3 -m pip install -r requirements.txt && PYTHONPATH=. pytest -q && node --check app.js && node tests/test_frontend.mjs && python3 scripts/validate_data.py`。实际 GitHub Actions 结果及所需 20 年财务覆盖仍待联网运行并验证。

## 本轮实际追加的原文财务数据（真实年度资料）

已从用户现有的 ArcelorMittal 2023 Form 20-F 和中国东方集团 2019–2025 年报 PDF 核对损益表，新增可重复执行的 `scripts/import_local_annual_statements.py` 及 `imports/financials/locally_verified_annual_reports_2019_2025.csv`。包括营业收入、正数口径的销售成本、毛利、营业利润、归属母公司的净利润。中国东方原币种 RMB 千元已转成 CNY million。新增收入数据**不是模拟数据**。连同之前已有 ArcelorMittal 2024–2025，覆盖率为 **12/200 公司年**（独立二次核验 0/200），不是全部完成。公开网站引用原报告名称及官网/交易所首页，私有 OneDrive 直链和 PDF 二进制不打包到公共 GitHub 项目。
