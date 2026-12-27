# TTL 核查续批 b（2026-12-27）

范围：TTL 残留面。ttl 首批（prompt/performance/storage/env/
activation/avatar）、expiry/clock/retention/lease/grant 已判定面
未重做，探针先实证。判定扩唯一权威 `src/common/ttl_value.py`
（`judged_ttl_timedelta` / `approval_timeout_or_raise`，委托
duration_value，不另立副本）。

## 真缺陷与修复
1. memory kernel `store` ttl 数字秒/串/bool/容器崩 TypeError
   （agent_bindings 发的正是数字秒）；负 timedelta 生而过期、
   天文 timedelta 近永久、`timedelta(0)` 读 tier 默认非立即过期。
   现 ttl 只认判定 timedelta/数字秒，零立即过期，垃圾中性
   ValueError 不回吐。
2. agent_bindings ttl 无界 `finite_nonnegative`，天文值照收且
   数字传 kernel 必崩。现委托 `judged_ttl` 有界判定。
3. workflow 审批 `timeout_seconds` 垃圾崩 `int()`、天文值铸
   近永久审批、负值生而过期、bool 读 1 秒。现 None/0 仍无
   过期（既有调用口径），余只认判定正 TTL，垃圾中性拒绝；
   `create_approval` 与 `create_decision_approval_once` 同口径。
4. toast title/body 容器 repr（含 secret）上屏、dedupe_key
   容器骑行、level/action 容器 repr 进错误、now 天文使
   expires_at == now 永不过期。现 title 只认真文本、body/
   dedupe 垃圾读空/None、错误不回吐、now 只认判定 epoch。

## 验证
守卫 `tests/test_ttl_check_b_guards.py` 先红 4 后绿 4；
+ttl 首批/toast 回归 14 passed（1 红为 venv 缺 cachetools
既有环境，`--noconftest` 高载标注，终态以 CI 为准）；
agent_bindings+expiry 回归 14 passed；ruff F,E9 净。

残留：存量坏行只清洗不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮）。未验：CI 终态、全量 conftest、常驻旧树、
Windows 真机、真账号。
