# Global Steel Financial Dashboard V4.0 — 全新 GitHub 项目

**项目类型**：Python 抓取与数据校验 + 单页静态 Web 应用 + GitHub Actions + GitHub Pages。这是此前全新仓库初始版本的 2026-12-17 增量交付，不覆盖既有线上网站。

## 当前能力与重要限制

- 十家企业配置；统一白色/蓝色商务风格单页看板，覆盖市场价格、市值、盈利能力、资产负债、现金流、分部、同业、报告库、数据覆盖状态。
- 年度、单独季度、四季度 TTM（限有连续 4 个独立季度来源的流量指标）、同比输入一致性；20 个完整财年目标：**2006–2025**。当年 2026 季度单独显示；模型引用仅到 2025。
- 附件模型提取 **726 条集团参考指标、504 条分部参考记录**，与已核实披露记录分开保存在 `data/model_reference.json` 和 `data/segment_model_reference.json`；仅选择「Show analyst-model reference (unverified)」后显示。模型是分析参考，不是逐条核验的证券披露源。未披露或未验证指标为 `Unavailable`。
- Excel 参考定义来自附件 `4q25-arcelormittal-analyst-model.xlsx` 的 `Model Guide`、`Glossary & Suggestions`、`P&L + reconciliations`、`BS`、`Cashflow`、`ROCE and ROE`、`Input sheet segment`、`Capex`；不随包附送原文件（非公开授权状态未知）。
- 市值必须有对应上市地、价格交易日、实际发行在外股数及日期；**绝不用 EPS 加权平均股数**，缺失则不显示。
- USD/CNY 官方基准汇率需按官方披露明确录入；浏览器允许手动展示汇率，始终保留原值。HKD 需要独立的 CNY/HKD 汇率，不能假定 USD/CNY 一步换算。
- 价格抓取使用可用时的 Yahoo Chart EOD JSON 第三方来源。没有可靠 API 时保留已发布记录、记录失败；不宣称实时报价。
- 财报自动下载基于**已经人工核实的官方 URL 清单**，支持 PDF 格式与尾部完整性检查、SHA-256 去重和 HTML 原文链接；**未实现自动发现 20 年全部官方报告**。
- 自动财务数值导入仅接收已审阅的官方来源 CSV；目前仅有 SEC 20-F 的部分 XBRL 映射（尚未线上执行成功）；尚未完成所有监管披露网站的自动抽取。

## 新仓库创建与部署（中文步骤）

1. 下载并解压 ZIP，创建一个**空白 GitHub Repository**，例如 `global-steel-financial-dashboard-v4`。不要把本项目直接覆盖已有 `jtpuff/steel-financial-dashboard` 线上仓库。
2. 从解压后的项目根目录执行：

   ```bash
   git init
   git branch -M main
   git add .
   git commit -m "feat: initialize Global Steel Dashboard V4"
   git remote add origin https://github.com/<YOUR_USERNAME>/<NEW_REPOSITORY>.git
   git push -u origin main
   ```

3. 在 GitHub 仓库 `Settings → Pages → Build and deployment → Source` 选择 **GitHub Actions**。
4. 打开 `Actions → GitHub Pages Deployment`，手动 `Run workflow`，等待 Pages job 完成；在 Pages 设置页查看实际网站地址。**本包的代码没有代替用户创建新远端仓库，也没有部署到线上。**
5. 允许该仓库 Actions 的写权限：`Settings → Actions → General → Workflow permissions → Read and write permissions`。价格/财务/财报/FX 工作流需提交 `data/`；Pages 部署只需 Pages 写权限。
6. 本地启动：`python3 -m http.server 8000`，访问 `http://localhost:8000/`。不要用 `file://` 直接打开，因为浏览器需 `fetch` JSON。
7. 首次上传数据前，本地执行：

   ```bash
   python3 -m pip install -r requirements.txt
   python3 scripts/validate_data.py
   python3 -m pytest -q
   node --check app.js
   node tests/test_frontend.mjs
   ```

## 数据接入

- 企业列表：编辑 `data/companies.json` 中的 `id`、上市地、交易币种、报表币种及合并范围（以交易所/发行人最新信息核实，证券状态可能变化）。新增公司须有不同 `id`，上市地/股本市值配对。
- 财务披露：在 `imports/financials/` 中创建一个或多个 CSV，表头为 `company,metric,value,currency,unit,period,reporting_basis,scope,source_url,source_document,disclosure_date,verification_status`。举例的表头不是财务数据。`verification_status` 支持 `parsed` / `validated`，只能在确认原文后使用。**同一记录应保留原始报表单位；比较时只能同一可比口径。**
- 年度期间：`2025A`；独立季度：`2025Q4`；若报告只含累计 YTD，先根据同口径相邻累计期间相减得独立季度再录入。不得直接加总 YTD。追加的季度、修订版本需注明原文版本。
- 行情：`python scripts/update_prices.py`（可失败，保留旧数据）；需接入年度发行在外股数的时间序列才能安全计算市值（`data/prices.json` 的 `shares_outstanding`），该序列尚未自动导入。
- 分部财务：新增官方来源到 `data/segments.json` 中 `records`，每条包含 `company/segment_id/segment_name/metric/period/value/currency/unit/reporting_basis/source_url/scope/verification_status`，不把内部交易收入直接并为集团收入。2024 分部重组、重述区间需明确登记。
- 报告归档：先核实 `data/report_candidates.json` 的每条 `company,period,type,source_url,disclosure_date,version`（type 为 `pdf` 或 `html`），再运行 `python scripts/download_reports.py`。不会猜测 URL、越过访问限制或将 HTML 伪装成 PDF。
- 官方汇率：查验 CFETS 某日人民币对美元中间价后执行 `python scripts/update_fx.py --rate <CNY_PER_USD> --date YYYY-MM-DD --source-url https://<official-citation>`；来源/日期未提供时不会填充假汇率。定期工作流只能记录未更新状态；人工指定官方汇率通过 workflow_dispatch 输入。

## 自动化工作流

| Workflows | Trigger | Result |
|---|---|---|
| Daily Price Update | Working days + manual | Third-party EOD chart; source failures logged |
| Financial Statement Update | Weekly + manual | Imports reviewed CSVs; keeps prior facts |
| Financial Report Archive | Weekly + manual | Downloads pre-vetted official PDFs/HTML |
| FX Rate Update | Working days + manual | Manual verified official parity; automatic execution without data shows no update |
| Data Validation | Weekly + data/script push + manual | Validates coverage, identities and tests |
| GitHub Pages Deployment | Push to main + manual | Deploys static site |

**注意：**绿色 workflow 只能证明脚本正常运行，`data/update_status.json` 的 `changed_records`、`last_successful_update` 和 `data/data_coverage.json` 才能表示内容新增/校验程度。自动化过程不得用空值、0 覆盖历史记录。

## 目录与清理清单

- `index.html`、`styles.css`、`app.js`：单页网站。
- `data/`：独立数据集、已核实与模型参考隔离、覆盖率/任务状态。
- `financial_models/`：集团计算定义、财务函数。
- `scripts/`：导入、更新、下载、校验、模型参考导出。
- `tests/`：财务、数据导入、汇率、分部、PDF 与 JS 测试。
- `.github/workflows/`：6 个互相独立工作流。
- `reports/`：校验 PDF 文件后才存放归档。
- `CHANGELOG.md`、`VALIDATION_REPORT.md`、`DATA_COVERAGE_REPORT.md`：验收报告。

新建仓库不存在旧文件，**旧文件清理清单：无**。未来任何历史数据迁移均应独立核验来源，不可默认为已验证。

## 尚未完成的内容

1. 十家企业全部 20 年已验证财务数据、每家全部 20 年报告与分部重述整理。
2. 报告网页自动发现、PDF 表格内容识别、监管网站及公司 IR 完整适配器与备用站点自动切换。
3. 官方 CFETS 当日汇率自动抓取及历史 FX 正式披露汇率体系；HKD 辅助兑换路径尚未自动填入。
4. 股本时间序列及 20 年历史市值、上市地拆分/复权完整核验。
5. 浏览器端完整端到端行为与 Pages 线上验证；GitHub 远端仓库操作未执行。
6. 模型参考财年数字尚未逐条对比发行人原始报告验证；不得视为 verified coverage。

详见 `VALIDATION_REPORT.md`。项目是可扩展的**V4.0 起始工程**而非完成全部资料采集的生产上线版本。

## 2026-12-17 后续真实数据接入补充

本版包含 `imports/financials/arcelormittal_fy2025_release.csv` （官方 2026-02-05 2025/2024 财年及三期季度 IFRS 财务摘要），新增 `scripts/update_sec_financials.py`、`scripts/update_reports_sec.py`、`scripts/update_fx_ecb.py`、`data/fx_history.json` 及 `.github/workflows/update_official_sources.yml`。详情、验收结果及线上未验证内容见 `README_ZH_DEPLOY.md` 和 `VALIDATION_REPORT.md`；旧 README 中“未接入任何公开披露”是前一初始版状态，以本次报告为准。


### 2026-12-17 continuation

Includes a conservative exchange/issuer CSV price and issued-share importer, Yahoo host fallback, independent official-report link discovery queue, PDF reader/hash checks, ECB separate-series fallback, truthful non-green source failure status, historical market-cap date safeguards, and source/provenance unit tests. The dashboard still has partial financial coverage and the original remote `main` branch was not accessible; deploy to staging first. Chinese steps: `README_ZH_DEPLOY.md`.

## Source acquisition repair (2026-12-18)

The current source-fix archive adds verified-by-document transcription of annual consolidated P&L lines from user-held original PDFs for ArcelorMittal FY2021–2023 and China Oriental FY2019–2025. Together with FY2024–2025 ArcelorMittal data, the updated dashboard covers **12 of 200** target issuer-years, **zero** independently second-verified, **zero** externally fetched historical close records, **zero** downloaded report PDFs. Test baseline: **55 Python tests passing**; all 9 workflow YAML files parse; browser acceptance passes. Network and real GitHub Actions execution remain unverified. Original PDF source titles, issuer source index links and conversion basis are preserved in each row; no private OneDrive link is published. See `FIX_REPORT_2026-12-18.md` and the final section of `README_ZH_DEPLOY.md` for instructions and limitations.
