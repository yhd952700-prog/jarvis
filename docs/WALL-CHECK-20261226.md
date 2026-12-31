# WALL-CHECK 2026-12-26 记录墙核查

范围：任务墙/介绍墙消费面（`src/spaces/adapter.py`
`_tasks`/`_intro`/`add_task`/`update_task`/`delete_task`/
`create_space` 介绍/`migrate_legacy_spaces` 墙回填）。
record-check 已覆盖的 store 行判定（kind/payload/id）与
task-unify residual 的非 dict 计数不重做。

## 真缺陷与修复（新唯一权威 `src/common/wall_value.py`）

1. **一条坏行崩整墙**：存量非 dict JSON（`[1,2]`/`"hi"`/`42`）
   让 `_tasks` AttributeError，整个 Space 视图崩。现
   `wall_task_out` 判定：非 dict/无合法 item_id 不是墙任务，
   跳过不崩。
2. **写面 str() 化**：list 标题/assignee 存成 repr、list
   created_by 原样落盘、换行标题、100k 介绍无界。现标题
   单行 ≤500、assignee/created_by 单行 ≤128（created_by
   必填）、状态词表大小写规范化、介绍 ≤2000，非法拒绝
   ValueError（网关转 400），建空间介绍先判后建不留半成品。
3. **存量垃圾骑行视图/台账同步**：字符串时间戳崩排序/max、
   未知 status、异空间 space_id、额外键、巨标题原样进视图。
   现读面清洗：space_id 以行所在 Space 为准、未知键丢弃、
   坏时间读 0.0、未知状态读 todo、标题单行封顶 500、
   介绍封顶 2000；不回写存量行。
4. **重复 item_id 双任务**：同 id 两行视图两条、台账只能
   投影一条，删第一条第二条复活。现读面首条为准一条任务，
   update/delete 作用全部 backing 行，影子行不复活。
5. **迁移回填无判定**：legacy 墙任务字段原样 json 落盘，
   巨标题可撞 record payload 界拖垮整批。现回填前同走
   `wall_task_out`，坏行计数 `tasks_skipped_invalid` 跳过；
   介绍同走有界读。

## 验证

新测 `tests/test_wall_check_20261226.py` 先红 3 后绿 3；
+record-check 共 7 passed（`--noconftest` 主机高载如实
标注，终态以 CI 为准）。

## 登记残留

存量坏行/重复行不回写清洗（读面已隔离，删数据待 Hughes
批）；标题为空的存量任务读面保留空标题（计数诚实）；
legacy 空间本体 name/owner 判定归 space/owner 面未动。

如实未验：CI 终态、全量 conftest、常驻旧树未含修复。
