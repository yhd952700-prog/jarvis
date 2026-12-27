# 主体核查续批 c（2026-12-27）

范围：主体残留面——key_limits actor、skill_learn approver、
automation observe principal_present、world_interface filesystem actor。
前批（归一/写面/可见集/审批 actor）已判定面未重做，探针先实证。

## 真缺陷与修复（唯一权威 `principal_or_none` / `identity_or_none`）

1. key_limits：容器 actor 的 `str()` repr（含 secret）落盘
   `updated_by` 并进审计；换行伪造、`role:` 保留名、未归一拼写
   照存。现写面/审计/读面全判定，垃圾读空，`human:alice` 归一。
2. skill_learn：容器 approver 原样进 metadata `approved_by` 且草稿
   照启用；teach 容器 repr 进 binding actor 与 `last_taught_by`。
   现 approve/reject/teach 全判定，垃圾读空。
3. observe：容器/数字/bool principal 经 `str().strip()` 读
   `principal_present=True` 假主体，与 gate 的 `identity_or_none`
   口径不一致。现同 gate 口径判定。
4. world_interface：容器 actor repr 进 protected-paths 检查/审计。
   现 `principal_or_none` 判定，垃圾读 `ai`（仍走拦截检查，
   不冒充 human）。

## 验证

守卫 `tests/test_principal_check_c_20261227.py` 先红 4 后绿 4；
回归 principal-b + skill_learn round2 共 14 passed，2 红为稀疏树
缺 `src.ai.host_command` 既有环境（`--noconftest` 高载标注，
终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行只清洗读面不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号。
