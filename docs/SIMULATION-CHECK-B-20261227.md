# SIMULATION-CHECK-B 20261227（模拟核查续批）

范围：混沌场景发出形状残留面；simulation-check（适配信封/
verdict 回填）、chaos-check-b（报告时间戳/一致性）、
drill-check-b（证据判定/子进程/磁盘走）已判定面未重做，探针
只临时目录先实证全中。判定扩唯一权威
`src/common/simulation_value.py`（`chaos_passed_evidence_or_none`/
`chaos_error_text`），TS 核心不动。

真缺陷与修复：
1. **空证据假 passed 整份报告丢失**：演练函数回 `{}`/只有
   detail/带 error 键证据照读 passed，报告判定整份拒绝、
   入账时崩。现 passed 证据须非空且无 error 键，只失败
   该场景，报告照常判定入账。
2. **换行错误整份报告丢失**：异常消息含换行/控制字符照进
   evidence.error，报告判定整份拒绝。现错误文本单行化
   （控制字符读空格，脱敏口径不变）。
3. 空 detail 读默认文案「恢复验证通过」，不假失败。
4. **重放存重复行**：同一报告重复入账存两行（读面去重
   掩盖）。现同 drill_id 替换旧行，账本只留一份。

验证：守卫先红 4 后绿 4；窄回归 35 passed / 1 红为稀疏树
缺 settings-island.tsx 既有环境（`--noconftest` 高载标注，
终态以 CI 为准）；ruff F,E9 净。存量坏行不回写不删
（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真账号。
