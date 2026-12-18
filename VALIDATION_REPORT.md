# V4.0 开发、测试与外部验证报告

**截至 2026-12-17（中国时间）**。工作基线：用户先前保存的 `Global_Steel_Financial_Dashboard_V4_New_Repository.zip`（不是远端 main checkout；GitHub 连接未获授权/被网络策略拒绝）。未修改原有线上仓库。

## A. Implemented（已实现）

- 10 家公司、2006–2025 二十个完整财年目标、年度及独立季度、TTM 条件展示；浅色单页行情、盈利、资产负债、现金流、分部、Peer Analysis、财报库、覆盖率。
- 参考模型与发行人披露**严格分离**：726 条集团模型参考、504 条分部模型参考；模型数据不计入核验覆盖率。
- 2026-02-05 官方收益公告原文（Financial highlights, USDm）提取年度 2024/2025、季度 2024Q4/2025Q3/2025Q4 各 8 项披露指标共 40 个原始数值，另生成 10 项有来源的衍生比率。股价、股数、市值、ROCE、ROE、NFD 未因缺数据而虚构。
- 新增 SEC companyfacts 20-F 数据入口、SEC submissions 官方年报索引发现、ECB EUR/美元/人民币/港币同日交叉汇率（**不是 CFETS 中间价**）。均具有来源追踪、错误记录、空响应保护。SEC XBRL 入口目前仅适配 ArcelorMittal 的少量明确映射概念，不是 10 家完整财报抓取。
- 发行人年报 PDF/收益公告 PDF 的源链接已记录 2 条。实际 PDF 归档 0 份；失败保留链接、留存错误。
- 价格更新、官方 FX 更新和四项现有工作流之外新增官方数据同步工作流。与报告、价格、财务 CSV 工作流串行互斥，避免覆盖。

## B. Tested Locally（本地实测）

- Python pytest **31 项通过**；JavaScript `node --check` 与 Node smoke **通过**。
- 本地 HTTP 静态服务 + Chromium 无头浏览器实测通过：加载 10 家公司、21 个日期选项、2025 ArcelorMittal 披露数字、其它公司缺失提示、手动货币显示、模型参考独立开关、指标来源详情弹窗。页面无 JS 异常。
- 数据校验通过：年度 2/200 公司年有已抓取源行，独立二次核验 0/200；季度 3 期；有来源报告链接 2 条，落地 PDF 0；股价和官方交叉汇率仍 0。程序检测的结构错误 0、异常 0。
- 数据源适配器使用人工构造的**测试夹具**验证日期、单位、不可覆盖原则；夹具数字没有加入正式数据。

## C. Verified Online（线上核验）

- **发行人来源页面**：Web 网页检索直接打开官方 ArcelorMittal 4Q25 Earnings Release，读取 Financial highlights 的 USD million 2025/2024 和对应 Q4/Q3、FY 数值；对应 PDF 的发行人官网 URL 可定位。发布的原文包含 2025 销售额 61,352、EBITDA 6,541（单位 USDm）。这些数字只记为 parsed，尚未逐条复核财报会计附注。
- **原网站部署 / GitHub Actions / GitHub Pages 线上交互：未验证。** GitHub 代码访问在本环境返回 403/401，web 工具无法确认部署页面。不得把本地页面加载称为线上部署成功。

## D. Not Verified（未完成验证）

- 正式部署的页面 UI 和 GitHub Actions 历史执行结果；没有用户 GitHub 写权限的证据，未推送代码，未替换原网站。
- 外部数据脚本执行：SEC companyfacts、submissions 和 Yahoo Chart 在本次执行返回 HTTP 403；ECB 请求在本次执行返回 HTTP 404。均未新增外部自动抓取数据，失败记录于 `data/update_status.json`。已从官网原文人工提取的 40 条并不代表自动下载成功。
- 2006–2025 十家企业全部财报、EBITDA 组合法、NFD 组成、ROCE、ROE、业务分部、股本与 20 年股价、CNY/USD/HKD 历史 FX 的独立核对和完整覆盖。

## E. Known Issues（已知问题）

- SEC 对境外 IFRS XBRL 的 companyfacts 字段供应并不完整，少量映射不能自动等同集团模型；按会计口径校对后才可升级 `validated`。
- ECB 交叉汇率是同一日期两种对欧元参考价之比，**不是**中国外汇交易中心 CFETS 美元兑人民币中间价；某些网络/时间段可能无法抓取，缺失不推算。
- PDF 下载受限：未归档下载成功的 PDF，不可标为 archived；来源链接仍可点开。
- Yahoo 历史原始收盘价不能当作复权价；市场值需要同一证券市场相同日期可用的已核对实际股数；目前缺失。
- Peer Analysis 跨公司披露口径、币种、合并范围及分部重述仍需逐条认证；UI 拒绝隐式比较，但不保证所有披露语义已同口径。
- 线上 Actions 未执行，workflow 语法与权限/调度需待新仓库实际运行才能完成线上验收。

**生产级 10 × 20 年真实数据覆盖尚未完成。本包是部分真实数据的可部署工程版本，不是宣布完成的生产服务。**


## 本轮继续开发的本地测试与真实来源状态（2026-12-17）

**Implemented:** 官方网站报告候选发现（unreviewed 队列与原已核实链接分离）、双 Yahoo 图表主机回退、真实 CSV 历史收盘价/实际发行股数导入、PDF 结构与哈希复核、ECB 单币种独立请求回退、GitHub 工作流诊断后失败提示、新的来源合同与模型单元测试。页面对历史市值使用**股价日期相同**的实际发行股数（缺失则 Unavailable）；不向过去延续当前股数。

**Tested Locally:** Python `PYTHONPATH=. python -m pytest -q`：42 passed；Node 语法检查与前端 smoke 通过；HTTP + Chromium 浏览器交互 smoke 通过；`scripts/validate_data.py` 结构错误 0、异常 0。参考 Excel 的精确公式测试覆盖 2023Q1 EBITDA、2022Q1 NFD/FCF、2013 ROCE/NOPAT。2022 前期模型中部分组件为未舍入值，显示的 EBITDA 可能有微小残差，不可强行修改源值来使其相等。

**Verified Online:** 无。此环境对 GitHub 仓库、GitHub Pages、Yahoo、SEC、ECB 官方接口及发行人 PDF 下载均返回 HTTP 403。没有线上 Action run ID、线上 screenshot 或成功部署证据。`SOURCE_PROBE_LOCAL.json` 是本地网络可达性诊断，不是 GitHub Actions 记录。

**Coverage:** 按 `data/data_coverage.json`，目标 200 公司年，具发行人来源字段的年度记录覆盖 2 公司年（ArcelorMittal 2024、2025），经独立核验 0；季度 3 期；参考模型 726 条单独存档；真实价格 0 条；实际下载 PDF 0，原文链接 2。其余 198 个公司年尚未取得可用正式记录，**不满足**十家公司二十年全面覆盖。

**Known limitations:** 官方源与行情受限；中国十家上市公司中的九家公司未完成实报财务数字接入；报告自动发现仅会提取可从公开官网索引页直接识别的链接，未覆盖所有动态交易所披露查询/登录与历史全部年份；市值要等历史真实股本；FX 没有实时正式 CFETS 中间价；原仓库 main 无法比较或安全替换。需要远端 main checkout 和 GitHub Actions 实际运行记录，方可认定 Verified Online。

## 2026-12-18 最新修复与历史原文追加后的覆盖状态（替代上方过时快照）

之前关于 **2/200** 与 **42 tests** 的段落是 2026-12-17 原始版本的历史快照，不是本版本最终状态。最终结果以本节和 `FIX_REPORT_2026-12-18.md` 为准：

- 本地 Python **55 passed**；Node 语法检查、Node 前端 smoke、Chromium 交互测试通过；JSON 验证与 9 个 Actions YAML 检查通过。
- 年度披露覆盖 **12/200 公司年**（ArcelorMittal 2021–2025；中国东方集团 2019–2025）。独立二次核对 0/200；真实日股价 0，实际财报 PDF 归档 0，已取官方汇率 0；未经网络环境验证时绝不能标记外部抓取成功。
- 用户已有年报 10 组年度综合损益表实际提取：新增 50 个来源报表原始字段和 20 个计算比率，累计 dashboard 120 条年度/季度/比率记录；所有原文文件已保存于用户 OneDrive，私有路径不公开。公开记录 `source_url` 指向官方披露索引（不是 PDF 文件直链），原始文件名称与数据字段均可追查。
- 新的 Yahoo/A 股 Eastmoney/NYSE Stooq、ECB 静态历史 CSV、SEC 老报告索引处理和报告 HTML 备用源，通过测试夹具测试；沙盒对外请求仍受 403 网络限制、GitHub 实际运行未核实。
