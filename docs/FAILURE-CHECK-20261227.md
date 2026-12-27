# FAILURE-CHECK 2026-12-27

范围：失败残留面——双引擎 model_failure 契约（envelope/
build_request/unwrap/client/sidecar transport）+ llm_support
describe_model_failure/_retry_advice 适配面。网关失败归类
（exit-check）、错误形状（error-check）、failover
（failover-check）已判定面未重做，探针先实证。

真缺陷与修复（新唯一权威 `src/common/failure_value.py`，
params 清洗委托 `log_value.judged_jsonable`）：

1. 容器 space_id `str()` 化 repr（含 secret）进 IPC 信封、
   天文长度照收。现只认有界单 token，垃圾读 global_legacy。
2. 容器 method unhashable 崩、裸串 params 崩、secret 键
   params 原样进请求。现判定，垃圾 fail-closed 不回吐，
   secret 键丢弃。
3. 非映射 response/error 崩 unwrap，容器 error name/message
   repr（含 secret）进抛错，refusal params 原样存。现全判定
   中性兜底。
4. 非 callable transport、transport/sidecar 异常原文
   （含 secret）回吐、非映射 sidecar outcome 崩。现只留
   类型名，malformed fail-closed。
5. 适配面 verdict 非映射崩、容器 label/advice repr 上屏、
   缺 label KeyError、drift 抛错回吐整个 verdict。现判定
   文本，垃圾 drift 中性抛错。
6. `_retry_advice` 裸串 failed 逐字拆、一坏行毒化
   transient 事实。现只认 list/tuple 真行，容器 error 跳过，
   好行照判。

验证：守卫先红 7 后绿 7 passed；回归 model-failure 既有
5 例中 2 passed、3 红为 sparse 树缺 sidecar 入口既有环境
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；
premerge-gate 见 journal。

残留：存量坏行只清洗不回写（删数据待 Hughes 批）。
如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真 sidecar 判定（sparse 树缺入口）。
