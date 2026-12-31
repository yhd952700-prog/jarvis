# SUMMARY-CHECK 2026-12-27（小结核查）

范围：健康小结残留面 `src/ai/health_summary.py`
（add_point/import_csv/daily_summary/export_fhir/delete_all）；
digest 每日/晚间小结、context 确定性摘要、descriptive 统计、
ledger 月小结、decision-twin 小结已判定面未重做。探针先实证。

真缺陷与修复（新唯一权威 `src/common/summary_value.py`）：
1. 容器 space_id/source/recorded_at repr（含 secret）骑行落盘，
   容器 metric 未知指标错误回吐。现全判定，垃圾中性 HealthError
   不回吐、零写入。
2. bool/NaN/inf/串/容器/天文 value 照收或崩，NaN/inf 进日均值。
   现只认有限有界真数字。
3. 10 字符垃圾日期照收成小结日。现真 ISO 日期（可带时间尾）。
4. 篡改存量行崩 daily（坏 value）、export（未知 metric/缺 unit）、
   delete（非 dict 行）；伪造 unit/source 骑行导出。现 summary_point
   清洗跳过坏行，unit 只认指标表，delete 只删本空间 dict 行、
   垃圾行留存不计数。
5. import_csv 容器 csv_text/source 崩/骑行，CSV nan/inf 照加。
   现形状判定，坏行计数 rejected。
6. int/float 同值去重键不同照加重复。现清洗后字段比对去重。

验证：守卫先红 5 后绿 5 passed；回归 cap9+守卫 9 passed
（--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净。
残留：存量坏行只跳过/留存不回写（删数据待 Hughes 批）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真手表数据。
