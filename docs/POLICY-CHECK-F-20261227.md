# POLICY-CHECK-F 20261227 策略核查残留面

判定扩入既有唯一权威 `src/common/policy_value.py`
（judged_metadata/judged_epoch，委托 strict_int 不另立副本）。
policy-check a/b/c/d/e 已覆盖 policy_value 形状、kernel/
enforcement/retention/selfmod、网关 pending/写门/审批 scope、
update/retention 契约、authority_mode、audit_policy、budget
policy、email Space；本批查 gateway policy 残留面（bearer
三头/epoch/evil metadata/确认开关/审批请求形状）。探针先实证。

真缺陷与修复：
1. **危险确认可被字符串关掉**：HostCommandConfirmRequest
   enabled 非 StrictBool，`"false"`/0/1/`"yes"` 强转——传
   `"false"` 即关危险命令一次确认。现 StrictBool，只认
   JSON true/false，与 consent-check-b 九门同口径。
2. **垃圾私有头遮蔽合法旧头**：validate/optional 两面
   `x_jarvis or x_liuhao`，私有头垃圾时合法旧头被丢，
   optional 读匿名、validate 401；Authorization 还错位
   传进旧头参数。现三头原样按序判定。
3. **epoch 强转放行/崩**：account_epoch True/1.9/`"1"`
   int() 强转匹配放行（auth refresh 面已判定、policy 面
   不一致）；node security_epoch 垃圾 TypeError 崩 500；
   容器 sub repr 查账号。现 judged_epoch 双边判定，
   垃圾 401 fail-closed，容器 sub 不查不 repr。
4. **evil metadata 钩子**：dict 子类 get 钩子在 human/
   admin/idle 三面崩且 secret 外抛。现 judged_metadata
   只认 plain dict，钩子不跑。
5. **审批请求无界**：actions 一万条/空/十万字、target
   空白/十万字/换行照收进 grant。现 actions ≤64 条、
   每条 ≤128 单行无空格，target ≤512 单行非空。
6. **risk tier 垃圾崩**：垃圾 action unhashable 崩远程
   批准判定。现垃圾读 UNKNOWN fail-closed；confirm_
   wildcard 只认真 True。审批拒绝日志不再记异常原文。

验证：守卫先红 7 后绿 **7 passed**；回归 policy a/b/b2/
c/d/e/f + auth-session + vocabulary **59 passed**
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行只清洗不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
