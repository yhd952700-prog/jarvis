# OWNER-CHECK-B 2026-12-26 负责人核查续

范围：owner-check 未覆盖的 owner 旗标与存量状态面——治理急停/暂停/工具白名单、
运营台暂停/接管/锁定、桌面暂停恢复/审批。判定扩入既有唯一权威
`src/common/owner_value.py`（`owner_flag` 只认真 bool、`owner_actor_or_empty`、
`stored_flag`），不另建权威。

## 真缺陷与修复（探针先实证）
1. `owner="false"`/`1`/`"yes"` 真值解除急停、恢复暂停、授予/撤销工具；
   现只认真 True。trigger actor/reason list 原样落盘，现清洗。
2. 治理 scope/target：`resume(scope="bot", target="")` 落 else 恢复全部；
   现 scope 词表 + bot/task 必须有效 target，非法拒绝零改动。
3. 治理存量形状：estop 非 dict 崩、paused_bots 字符串子串命中、白名单
   字符串逐字拆（工具 "r" 可用）；现存量清洗 fail-closed，垃圾容器保停、
   白名单垃圾读显式空（全拒）。
4. 运营台存量形状：paused 字符串子串暂停、paused_bots/takeover/lock/
   balance 垃圾崩；现容器判定不崩不子串，锁垃圾旗标 fail-closed 已锁定。
5. 运营台写面：`set_paused(paused="false")` 真暂停、list bot/actor 落盘、
   `auto_recharge="false"` 真值开；现严格判定拒绝/清洗。
6. 主人凭据：unlock verifier 返回 `"false"` 真解锁、`can_unlock="false"`
   绕防锁死；现只认真 True。
7. 桌面：`resume(by_owner="false")` 清粘性暂停、approver 返回 `"false"`
   真批准、垃圾 origin 降级弱暂停；现只认真 True，垃圾 origin 读 safety
   粘性暂停，reason/actor 清洗。
8. claim 存量非 dict 行崩，现读无持有者；审计 actor 空/垃圾不再冒充 owner。

## 验证
守卫 `tests/test_owner_check_b_20261226.py` 先红 4 后绿 4；+owner-check
共 12 passed。回归 governance/estop/desktop 44 passed + 1 稀疏树缺前端
文件环境红；bot-lifecycle/chaos-ops 11 passed + 1 同类环境红
（`--noconftest` 主机高载，终态以 CI 为准）。

残留：存量坏行读面清洗不回写（删数据待 Hughes 批）；常驻旧树未含修复；
CI 终态未验。
