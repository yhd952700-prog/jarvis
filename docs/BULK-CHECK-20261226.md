# BULK-CHECK 2026-12-26

范围：Salesforce Bulk Job 写/读面、告警 `add_rules` bulk-add 容器、
Bulkhead 配置/注册表。batch-check 已覆盖的 batch_result/工具批量/
网关任务批量/批量雇佣不重做。

新唯一权威 `src/common/bulk_value.py`，探针先实证：

1. **Salesforce 写面无判定**：list/换行 object、垃圾 operation/
   contentType、upsert 缺 externalIdFieldName 照发；`records="abc"`
   逐字 NDJSON、空/非 dict/不可序列化/无界记录照传；close state
   `"false"` 照发；list job_id str() 化进 URL。现写前判定拒绝，
   零调用。
2. **bulk_insert 假成功**：`wait_for_completion="false"` 真值等待、
   max_wait 垃圾/NaN/inf、upload 返回 False 仍 close、job 无 id 仍
   upload、Aborted 非终态等满。现 wait 真 bool、等待有限带宽、
   记录先判、upload 失败 RuntimeError、终态含 Aborted。
3. **Bulk Job 读面**：非 dict 载荷崩、list id/数字 state/bool 与
   字符串计数原样骑行、extra 别名。现清洗读空/0，extra 副本。
4. **Bulkhead 配置**：max_concurrent 0/负/bool 照收、字符串迟崩、
   queue -2 读无限、timeout NaN/负照收、list name 骑行；注册表
   list name unhashable 崩、空/换行名照建。现构造判定，acquire
   timeout 同权威，注册表坏名 get/remove 读 None/False。
5. **add_rules 容器**：裸字符串逐字、None/非 AlertRule 崩
   AttributeError、同批重复 id 后行覆盖且 changed 双计。现容器
   有界判定、重复 id 整批拒绝零写入。

验证：守卫先红（权威缺失）后绿，见
`tests/test_bulk_check_20261226.py`；终态以 CI 为准。

残留：存量坏行不回写；Salesforce 真账号未验；Bulkhead 既有
queue 公平性口径未动。
