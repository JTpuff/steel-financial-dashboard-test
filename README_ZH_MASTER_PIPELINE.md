# V4.0 Master Pipeline — 安全增量部署与一次运行

本更新包含 `.github/workflows/full_pipeline.yml`、`scripts/run_full_pipeline.py`、`scripts/common.py` 和 `tests/test_full_pipeline.py`。
**这是代码安全增量包，不包含任何历史 data/、reports/，不会覆盖现有 48,858 条股价、16 公司年度或已下载的 PDF。** 包中没有旧数据快照，不要重新上传旧的 FULL-SNAPSHOT。

## 部署

1. 解压安全包，将里面的代码文件按原文件夹层级复制到 GitHub **测试仓库** `steel-financial-dashboard-test` 的 `main`；保留其它代码、`data/`、`reports/`。不要把顶层 ZIP 文件夹当作一个子目录上传。
2. 维持之前配置的 **Actions → Workflow permissions → Read and write permissions**，以及 Repository secret `SEC_USER_AGENT`（有效联系邮箱）。本包不需要也不包含任何密钥。
3. 在 **Actions → Full Pipeline → Run workflow** 选择 `main`，`mode=full`，年份 `2006` 至 `2025`，`max_documents=2`，运行一次。
4. 打开该运行记录的 **Artifacts → full-pipeline-diagnostics**，直接查看 `PIPELINE_REPORT.md`、`PIPELINE_RESULT.json`、`data/update_status.json`。若运行通过数据校验与回归测试，报告会与有效的部分更新数据一起提交到仓库根目录，即使有单个数据源失败；如数据校验或回归失败则禁止提交。无论是否成功，都可以在 Artifacts 下载报告；数据源失败仍会使工作流红色，不会静默假装成功。

## 工作内容和安全边界

一次 Python 环境安装依次进行：原始数据校验、股价、ECB 欧元交叉汇率、现有财务 CSV、SEC XBRL、CNINFO 年报发现、**最多2份** CNINFO 原文 PDF（仅进入未核验队列）、SEC 披露索引、已有指定 PDF 下载、最终覆盖率校验、Python / JavaScript 回归测试。中间某一个远程源报错，其它模块仍独立执行，完整错误都写入总报告；基础数据校验不过则停止新增抓取。对官方访问限制保留报错和已存数据，不绕过限制、不捏造财务数字。

`no_new_data` 不是新增数据成功；`skipped_no_eligible_links` 不是 PDF 下载成功。`actual_company_years` 与 `verified_company_years` 分别显示历史覆盖和独立核验覆盖。CNINFO 发现的 PDF 不会被计作已核实财务数据。启用 `mode=validation_only` 可在无需网络等待的情况下，只运行本地校验与回归测试。

默认只有 **手动** `workflow_dispatch`，不自动生成新的定时任务。旧的各模块定时 Workflow 仍存在（没有被本包修改），可能继续在原有时间运行；如需完全改成只跑 Master Pipeline，需另外审慎调整旧定时配置，避免改变现有生产计划。所有相关 workflow 共享 `dashboard-data-writes` 并发锁，降低同时写入冲突。

## 范围和已知限制

这个更新将现有抓取器整合为一个入口，**不声称已经补齐 200/200 公司年度或 2006–2025 年历史财报，也没有改变未验证财务值的质量等级**。当前可在本地跑回归测试；在线 SEC、CNINFO、PDF 和 GitHub Actions 结果必须以测试仓库新一次运行的产物为准。`full` 模式在抓取源不稳定时仍可能红色，报告可指出具体失败原因。PDF 可能增加仓库大小，单份受现有下载器大小限制；若超出 GitHub 文件大小上限，报告仍会以 Artifact 保留，但提交将失败。
