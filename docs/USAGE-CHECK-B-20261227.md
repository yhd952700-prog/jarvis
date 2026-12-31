# 用量核查续批 b 2026-12-27

范围：用量残留面——双引擎 usage_report judge 回填/入参。
适配 envelope（report-check-b）、用量账本/BillingEngine
（usage-check）、spend 已判定面未重做，探针只临时目录实证。

真缺陷与修复（判定扩唯一权威 `src/common/usage_value.py`，
计数/tokens/金额委托 `spend_value` 不另立副本）：
1. 篡改 verdict 原样回填：容器 calls secret 骑行、
   cost_complete="false"、数值 NaN 成本、负 calls、bool
   tokens、share 9999、容器 trend。现只认 TS 核真发形状
   （金额规范串、complete 与 pricing_status/unknown 一致、
   share 0..100、trend 枚举、confidence 0..1、
   active_days 与 daily 一致、tip 与 unknown/空窗一致），
   垃圾中性 UsageReportContractError。
2. 负 day/month/unknown/bot/model/tip index 回绕最后一个
   条目。现 index 在界内不重复判定。
3. 非 dict verdict/daily 崩、容器 error 崩、未知 error
   message secret 回吐。现 error 只认已知类，message 只留
   已知转换前缀（ForecastError 有界），余中性。
4. 裸串 events 崩、容器 created_at/since str() secret、
   容器 days 骑行。现行/文本/days 全判定 fail-closed。

验证：守卫先红 22 后绿 23；窄回归守卫+dual usage_report
（真 sidecar）+usage-check+spend-check 38 passed
（--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净。
存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，
本线未删数据）。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真账号。
