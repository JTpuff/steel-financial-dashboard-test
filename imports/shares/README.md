# 股本证据导入

CSV 列：`company,date,count,currency,market,type,source_url,source_document,verification_status,period_specific_verified`。
`count` 为股数（不是百万股）；`type` 仅接受 `issued_outstanding`，不可导入 EPS 加权平均股数。
只有经独立核对并将 `verification_status=independently_verified`、`period_specific_verified=true` 且具有对应来源的记录，才可能进入市场市值计算。
请注意在股本变更日期之间，不能推断历史任何一天的实际股数；目前浏览器市场值仅采用适用日期明确的数据。
