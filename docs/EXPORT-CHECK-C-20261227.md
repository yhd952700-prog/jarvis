# EXPORT-CHECK-C 20261227

范围：导出残留面（蒸馏数据集导出/留出切分/考题生成 +
员工整实体导出）。export-check 已覆盖便携导出、export-b
组织组包、org-export 授权端点、portable 个人采集、
ledger/summary/calendar 导出已判定，未重做；本批探针先实证。

判定唯一权威扩 `src/common/export_value.py`
（judged_id_set/example_row/heldout_every，身份委托
judged_principal、行清洗委托 clean_export_value）。

真缺陷（探针先实证）：
1. exclude_ids 裸串 "ab" 逐字拆 a/b：该排除的考试集 ab
   泄漏进训练集、无辜 a/b 被排除。现裸串一个 id，含垃圾
   条目 ValueError fail-closed 绝不静默泄漏。
2. 容器 exclude/owners unhashable 崩。现判定拒绝。
3. 范例容器字段 repr（含 secret）骑行进训练 JSONL；
   垃圾行崩整批导出。现行判定跳垃圾留有效、secret 不骑行。
4. heldout_every "false"/NaN 崩切分、bool 读步长。现只认
   真 int 钳 [2,100000]，垃圾读默认 5；切分行先判定。
5. exam_items 裸串崩、容器 answer repr 成 expected
   keywords（含 secret）。现非 list/tuple 读空、行判定。
6. owners 裸串 "alice" 逐字拆跨账号导出 a 的员工；
   容器归属 str() repr；api_key 原样随包。现裸串一个
   owner、容器归属行排除、敏感键剥离；空归属 legacy
   行保留由网关层按 legacy 规则过滤（契约不变）。
7. 存量 store/employees 垃圾形状 AttributeError 崩。
   现读空。

验证：守卫先红 7 后绿 7；回归 distill-finetune+守卫
21 passed，旧导出三批守卫+员工跨机 22 passed
（--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净。
存量坏行不回写不删（删数据 Hughes 已批，须备份+清单+
CI 绿轮）。
