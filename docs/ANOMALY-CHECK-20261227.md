# ANOMALY-CHECK 20261227

范围：双引擎 data-anomaly judgement 适配残留面
envelope/build/unwrap/client/sidecar/judge；threshold
适配（threshold-check）、cost anomaly（cost-check）、
monitor 阈值（monitor-check）、TS data-anomaly 判定
核心未重做，探针先实证。

真缺陷与修复（判定唯一权威
`src/common/anomaly_value.py`，委托 `failure_value`）：
容器 space repr（含 secret）进 IPC 信封、十万字
space 照收，现只认有界单 token，垃圾信封读
`global_legacy`、垃圾 build Space 仍
`MissingSpaceError`；unhashable method 崩、未知
method 原样回吐、裸串 params 崩、secret 键 params
原样进请求，现全判定 fail-closed 中性报错，secret
键丢弃，真 typed 事实（phase/op 类别/数值事实串/
points 行/计数）保活；非映射 response/error 崩
unwrap，容器 error name/message repr 回吐、拒绝
params secret 骑行，现中性判定，真 TS 拒绝仍 typed
带 reason、params 清洗；transport/sidecar 异常原文
（含 secret）回吐、垃圾信封触达 sidecar 构造、非
映射 outcome 崩，现只留类型名，垃圾零触达，
malformed fail-closed；`judge()` 裸串 params 崩、
非映射 verdict 回调用方崩，现 params 同判定、
verdict 须映射。

验证：守卫先红 4 后绿 4 passed；回归 anomaly+
threshold+dual data-anomaly contract 11 passed，dual
data-anomaly 3 红为稀疏树缺 `sidecar/` 既有环境
（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净；premerge-gate 见 journal。

残留：存量坏行不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量
conftest、常驻旧树、真 sidecar 判定、Windows 真机。
