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

## 续批 b（同日）

范围：llm_support 失败汇总面——compose_execution_summary
记录行/字段、_ensure_failure_visibility、确定性兜底、
scrub_unverified_staff_mentions。model_failure 契约与
describe/retry 适配（首批）未重做，探针先实证。

真缺陷与修复（扩唯一权威 `src/common/failure_value.py`：
failure_record_rows/record_text/multiline_text）：
1. 非 dict 行/裸串 records 崩整表。现只认真映射行，坏行
   跳过好行照判，裸串/容器读无行。
2. 容器 assigned_employee repr（含 secret）上屏并进人名
   白名单；容器 name/capability/assigned/error repr 进模型
   prompt。现全字段判定有界文本，垃圾读默认/空。
3. 容器 goal_text repr 进 prompt。现判定有界多行文本。
4. _ensure_failure_visibility 非 dict 行崩、容器 name/error
   repr。现行/字段判定，summary 判定多行。
5. scrub 容器文本 repr 原样返回、天文长度照收、容器
   known_names repr 进白名单。现判定多行有界，垃圾读空。

验证：守卫先红 4 后绿 4 passed；回归 failure 首批+本批+
butler 汇总 25 passed，11 红为 --noconftest 缺 conftest
AUDIT_DB_PATH 既有环境（高载标注，终态以 CI 为准）；
ruff F,E9 净。

残留：存量坏行只跳过/清洗不回写不删（Hughes 已批删，
须备份+清单+CI 绿轮，本线未删）。
如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机。
