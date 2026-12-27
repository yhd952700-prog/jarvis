# APPROVAL-CHECK-C 2026-12-26

审批核查续批（approval-check-b2 残留面）：桌面审批绑定
（`src/ai/desktop_control/approval_store.py`）+ 主机命令 revoke。
ai-gate 形状归 approval-check-b2、主机指纹归 shell-check，不重做。

## 真缺陷与修复

判定归唯一权威 `src/common/approval_value.py` 新增
`binding_record_or_none`（白名单字段、consumed 真 bool、身份文本
token、epoch 带），桌面绑定写/读/消费同判定：

1. **list approval_id repr 落盘**：`str(["x"])` 成键，get/consume
   同 repr 命中。现坏 id put 拒绝、get 读无、consume missing。
2. **垃圾 record 毒化全店**：fingerprint list/kind 数字 put 照存，
   下次 load 全店 corrupt fail-closed。现 put 先判定拒绝，不落盘。
3. **consumed="false" 真值读已消费**；extra 内 token 骑行回吐。
   现 consumed 只认真 bool，extra 白名单剥离；存量垃圾行 load
   fail-closed corrupt，不静默重置。
4. **space/bot/kind/fingerprint 容器 repr 比对**。现只认文本精确比。
5. **now NaN/inf/字符串/bool**：cleanup 静默 0 或 ValueError 崩。
   现 epoch 判定拒绝。root 垃圾同拒。
6. **主机 revoke 无 canonical decider**（grant/deny 已有）：
   list/空/role: by 照转移并落 decided_by。现同判定拒绝。

## 验证

守卫 `tests/test_approval_check_c_20261226.py` 先红（权威缺失）
后绿 6 passed；回归 b2+binding-sweep+p0-ledger+host-approval
41 passed（`--noconftest` 高载标注，终态以 CI 为准）。

残留：存量坏行不回写（删数据待 Hughes 批）；pending list
无界既有；workflow 审批面归各自批次。未验：CI 终态、全量
conftest、常驻旧树、真桌面执行。
