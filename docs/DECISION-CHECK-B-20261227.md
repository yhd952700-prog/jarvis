# DECISION-CHECK-B 20261227

范围：情报决策双引擎适配残留面 envelope/build/unwrap/client/
sidecar + verdict 回填（intelligence/decision 四面消费）；
decision twin、casbin、approval、intel store 已判定面未重做，
探针只临时目录先实证全中。判定扩唯一权威
`src/common/decision_value.py`（intel error parts / verdict
exact 形状 / params 宽界委托 failure_value），TS 核心仍是
情报决策判定权威。

## 真缺陷与修复

1. **篡改 verdict 假执行**：forecast verdict
   `executed=True`/`approval_required=False`/
   `sensitive_action=False` 照回，payment 读成已执行免批准；
   额外 secret 键骑行。现 exact 形状：approval 恒 True、
   executed 恒 False、reasons 只认 TS 集且与 decision_ready
   一致、confidence 有界，并与本地 staged sensitive/
   confidence 对账。
2. **索引 -1 回绕/假动作**：score order/recommendation -1
   回绕选错方案、`decided_by_hughes=True`；risk
   `auto_action_taken=True`/probability 编造/alert -1；
   opportunity `contacted_anyone=True`/order -1。现 order
   只认排列、alert 与 breached 对账、probability 恒 None、
   auto/contacted/decided 恒 False、approval 恒 True，
   并与本地长度/dropped/rejected 对账。
3. **evil/容器 verdict 崩回吐**：evil dict verdict 钩子崩、
   raise source 容器 repr 回吐、action 容器回吐。现 plain
   dict exact 判定，垃圾中性 fail-closed 零回吐。
4. **信封身份伪造**：evil/container/十万字 space repr 成
   信封身份、secret params 进 IPC、未知 method 无界回吐、
   evil params 钩子。现 exact 有界判定、secret 键丢弃。
5. **错误/传输回吐**：容器 error name/message/reason/params
   repr（含 secret）回吐、transport/sidecar 异常原文回吐、
   垃圾信封触达 sidecar、sidecar malformed outcome 裸崩。
   现 error parts 只认 TS reason 集、message 不回吐、params
   清空、异常只留类型名、垃圾零触达、outcome 形状判定。

## 验证

守卫先红 4 后绿 **4 passed**
（tests/test_decision_check_b_20261227.py）；窄回归守卫+
decision 首批 **8 passed**（`--noconftest` 高载标注，
load 25、conftest 全量 OOM 未终态，终态以 CI 为准）；
真 TS resident 四面合法判定 + 拒绝路实测通过；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。如实未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真账号。
