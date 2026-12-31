# RECOVERY-CHECK 2026-12-27

恢复码生命周期残留面（身份内核 rotate/clear/verify/consume +
网关 can_rotate 显示面）；handoff 文件面（handoff-check）、
恢复钥匙包裹面（crypto-check）、invite 一次性码 helper
（invite-check-b）已判定面未重做。探针只临时目录先实证全中。

判定唯一权威 `src/common/recovery_value.py`（持有者结构/
签发/使用/入口可见/reason token，exact 类型）；哈希形状委托
invite_value `stored_code_hash_or_empty`，不另立副本。

## 真缺陷与修复

1. **并发双消费双双成功**：consume 校验与清码不在同锁，两线程
   都先验证通过再依次消费。现校验+消费同锁，消费前重查现行
   节点仍是验证时那一个。
2. **消费与轮换竞态杀新码**：旧码消费用验证快照清码，把刚
   轮换的新码哈希一并清掉，新码当场作废。现现行节点已变
   即中性拒绝，新码存活。
3. **限次并行绕过**：limiter check 在锁外、失败 register 在
   锁内，20 次并行猜测全部先过 check（上限 5）无一锁定。
   现 check+扫描+register 同锁串行。
4. **evil-eq 冒充自助注册**：成员节点 source/status 为
   `__eq__` 恒真子类时冒充 self_service+active 被签发恢复码，
   网关 can_rotate 同病。现 exact 字段结构判定（根=无父+
   depth0+root_id 本人；自助=exact source），两面同委托。
5. **重复哈希认错账号**：同一 recovery_hash 出现在两个账号
   时按 dict 序认第一个（实证认成 mallory）。现命中数恰 1
   才通过，歧义中性无效并计失败。
6. **删除根复活**：deleted 根可验证、消费后 status 回
   active。现删除/垃圾状态不签发不使用；停用根自救口径
   保留（可补发/使用/回 active），等批准自助可签发不可用。
7. **垃圾行崩验证**：accounts 里非节点行让 verify 抛
   AttributeError。现逐行判定跳过，主体与 dict 键须一致。
8. **clear reason 骑审计**：容器/secret/换行/十万字 reason
   原样进审计哈希链 payload。现只认机器 token，其余读空。

## 验证

守卫 `tests/test_recovery_check_20261227.py` 先红 7 后绿
7 passed；窄回归守卫+handoff+invite 两批+principal-e
26 passed（`--noconftest` 高载标注，终态以 CI 为准）；
网关 legacy recovery 单跑 1 passed，整文件 --noconftest
4 红为单例 manager 无 conftest 重置的既有环境（单跑绿）。
ruff F,E9 净。

残留：存量坏行读面清洗/跳过不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删数据）。如实未验：CI 终态、
全量 conftest、常驻旧树、Windows 真机、真账号重置全程。
