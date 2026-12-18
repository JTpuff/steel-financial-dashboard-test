# 真实股价导入（不可放测试/猜测值）

仅当取得交易所或发行人可追溯的原始 EOD 数据时，复制 CSV 到该目录。
列：`company,date,close,currency,market,price_type,source_url`。
其中 `price_type` = `raw_unadjusted_eod` 或 `adjusted_eod`；请勿将其混为一谈。
每条记录必须属于 `data/companies.json` 里的交易市场与币种；冲突仅报警，不覆盖历史数据。
运行 `python scripts/import_prices.py`，然后 `python scripts/validate_data.py`。
