# SCENARIO-CHECK-B 20261227 场景核查续批 b

范围：场景残留面——scenario_sim 入口形状、decision_twin
并发读改写、simulation 网关部分成功/快照一致；scenario
20261226/20261227、causal、simulation/chaos 已判定面未重做，
探针只临时目录先实证。判定扩唯一权威
`src/common/scenario_value.py`（exact_int_in_range/
scenario_number_fact/judged_scenario_name），名字精确判定在
worldmodel_value 唯一权威，结果数值精确判定在 causal_value。

## 真缺陷与修复

1. **evil int 绕抽样上限**：`trials=EvilInt(10**9)` 的
   `__lt__/__gt__` 恒 False 绕过 200000 上限，探针 OOM 被杀；
   seed/deadline 同类。现 trials/seed 只认 exact int 有界，
   deadline/各数值字段只认 exact int/float。
2. **evil float/str 骑行**：非有限错误回吐 evil repr（含
   secret 形态）、`__float__` 谎报数值、evil str `strip()`
   冒充方案名绕重名。现 exact 类型、错误零回吐、名字只认
   exact str；方案只认 exact ScenarioOption、options 只认
   exact list/tuple（evil 迭代器钩子不跑）；结果行数值同判。
3. **孪生并发丢写**：10 条并发 add 只剩 1 条（load-modify-
   save 无锁）。现 add/delete/clear/list/summary/snapshot
   同一进程内 RLock；跨进程并发未验（如实标注）。
4. **网关部分成功误报 422**：twin 写成功后 summary 读失败
   回 422，客户端重试会重复记。现写成功照回 entry/deleted，
   summary 失败读 None。GET /twin 改 snapshot 单次 load，
   summary 与 entries 不再跨 load 不一致；cheapest 取判定后
   结果行；网关数值/名字/kind 只认 exact 类型。
5. 溢出 RuntimeWarning 进日志：价格/交期抽样同成本一样
   errstate 静默，有限判定仍 fail-closed。

## 验证

守卫先红 6 后绿 6；窄回归见 journal（`--noconftest` 高载
标注，终态以 CI 为准）。ruff F,E9 见 journal。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号、跨进程孪生并发。
