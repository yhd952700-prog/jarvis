# THRESHOLD-CHECK 20261227

范围：双引擎 anomaly thresholds 适配残留面
（envelope/build/unwrap/client/sidecar/judge_anomalies）；
alert-rule 适配（rule-check）、monitor 阈值
（monitor-check）、TS anomaly-thresholds 判定核心未重做，
探针先实证。

真缺陷与修复（判定唯一权威
`src/common/threshold_value.py`，委托 `failure_value`
不另立副本）：

1. 容器 space `str()` repr（含 secret）进 IPC 信封、
   十万字 space 照收。现只认有界单 token，垃圾信封读
   `global_legacy`，垃圾 build Space 仍
   `MissingSpaceError`。
2. unhashable method 崩、未知 method 原样回吐、裸串
   params 崩、secret 键 params 原样进请求。现全判定
   fail-closed 中性报错，secret 键丢弃，真 typed 事实
   （numeric fact parts、percentile outcome）保活。
3. 非映射 response/error 崩 unwrap，容器 error
   name/message repr 回吐。现中性判定，真 TS 拒绝仍
   typed 带 reason。
4. transport/sidecar 异常原文（含 secret）回吐、垃圾
   信封触达 sidecar 构造、非映射 outcome 崩。现只留
   类型名，垃圾信封零触达 sidecar，malformed
   fail-closed。
5. `judge_anomalies` 篡改 spend/task/load 行崩（裸串
   逐字拆）、篡改 verdict 崩/回吐（非映射 verdict、
   容器 threshold、越界 flagged indices、bool 计数、
   容器 error message）。现行/verdict 状态/计数/阈值/
   索引全判定 fail-closed，回填前判定日期/员工 id。

验证：守卫先红 6 后绿 6 passed；回归 threshold+
failure+monitor-c 19 passed（`--noconftest` 高载标注，
终态以 CI 为准）；dual anomaly 3 红为稀疏树缺
`sidecar/` 既有环境（SidecarUnavailableError）；
ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量
conftest、常驻旧树、真 sidecar 判定、Windows 真机。
