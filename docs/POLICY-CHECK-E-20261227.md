# POLICY-CHECK-E 20261227 策略核查残留面

判定扩入既有唯一权威 `src/common/policy_value.py`
（judged_policy_int/text/usd_text/ms，委托 wire_int/
single_line_text/finite_number/failure_value 不另立副本）。
policy-check a/b/c/d 已覆盖 policy_value 形状、kernel/
enforcement/retention/selfmod、网关 pending/写门/审批 scope、
update/retention 契约、authority_mode、audit_policy；本批查
budget policy 适配面（evaluate_usd/usd_to_micro/评价读面/
normalized）+ email policy Space 形状。探针先实证。

真缺陷与修复：
1. **假 hard_stop/is_active**：evaluate_usd_budget
   `bool("false")` 读 True，软提醒变硬停/停用变启用；
   unpriced True/`"5"` int() 强转、容器崩；limit/observed
   容器 str() repr（含 secret）进 IPC、NaN/inf 照送；
   scope/space 容器 repr 骑行。现旗标只认真 True、金额只认
   有限数（垃圾 ValueError 零触达核心）、id 单行判定、
   unpriced 只认真 int。
2. **usd_to_micro 强转**：容器/bool/NaN str() 进 IPC，
   结果 micro bool int() 读 1。现入口判定拒绝、结果
   wire_int 判定。
3. **评价读面垃圾崩/骑行**：_evaluation_from 容器
   policy/scope/space/recommended_action repr 骑行、
   amount/warn/unpriced bool int() 读 1、remaining float
   截断、utilization 容器骑行、window inf OverflowError
   崩、incident 非 dict 崩。现全判定（垃圾读 0/空/None/
   none），incident 只认 dict。
4. **normalized/moment 形状**：BudgetPolicy normalized
   容器 int() 崩、id 容器骑行；_moment_ms 垃圾 now 崩
   AttributeError。现判定读面、now 类型中性报错。
5. **email Space repr**：_call 容器 space_id str() repr
   （含 secret）进信封与 params。现 judged_policy_space
   判定，垃圾读空（advisory 不阻断）。

验证：守卫先红 5 后绿 **5 passed**；回归 policy a/b/b2/c/d/e
+ budget 三批 **50 passed**（`--noconftest` 高载标注，终态
以 CI 为准）；ruff F,E9 净。

残留：存量坏行只清洗不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。
未验：CI 终态、全量 conftest、常驻旧树、真 sidecar
budget/email 判定、Windows 真机、真账号。
