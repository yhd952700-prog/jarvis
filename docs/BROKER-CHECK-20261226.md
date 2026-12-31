# BROKER-CHECK 2026-12-26

经纪核查：HostCommandBroker 本体残留面 + 本地证明 broker 等待面。
shell-check/host-check-b 已覆盖 shell_value 请求/模型/审批指纹/
correlation-source 门，不重做；确认票据 broker 已由
automation_value 硬化，不重做。探针先实证。

## 真缺陷与修复（新唯一权威 src/common/broker_value.py）

通用判定委托 shell_value（token/reason/sandbox）与 duration_value
（等待超时）；本模块只管经纪裁决形状。

1. **审批假值放行**：`approvals.consume()` 返回字符串 `"false"`
   真值读，DEFER 命令照执行；空 granted_id 照消费。现 granted_id
   须判定 token、consume 只有真 `True`，否则走新建审批单。
2. **垃圾 id 崩/骑行**：list granted_id 崩 submit、审批单
   approval_id 容器骑行进事件。现判定清洗，垃圾读 None。
3. **策略垃圾崩/换请求**：policy 返回字符串/None 崩 submit；
   policy 换一个 request 时审计显示另一条命令、执行原命令。
   现 policy_decision_or_none 判定（真决策/同一 request/真
   outcome/reason/sandbox/id），垃圾或崩溃一律 ERROR fail-closed。
4. **执行结果形状**：executor 非 dict 结果照记成功、exit_code
   容器/敏感键骑行进审计。现非 dict 为执行失败 ERROR，dict 只留
   标量、exit/returncode 判定、敏感键剥离。
5. **白名单热重载旗标**：catalog.from_file="false" 真值可触发
   重载替换目录。现只有真 True。
6. **本地证明等待**：wait_until_ready(inf) 永久挂、字符串/None
   超时崩。现 wait_timeout_seconds 委托 duration_value，
   垃圾读安全默认、封顶 60s。

## 验证

守卫先红 6 后绿（tests/test_broker_check_guards.py）；
回归 broker/capability/approval/enablement/shell-guard 见 journal。
`--noconftest` 高载标注，终态以 CI 为准。

## 残留

存量坏行不回写（删数据待 Hughes 批）；CI 终态、全量 conftest、
常驻旧树、Windows 真机未验。
