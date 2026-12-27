# GRAPH-CHECK 20261227

范围：图残留面——双引擎 graph_summary 适配
envelope/build/unwrap/client/sidecar/judge + 调用方
graph_summary_memory verdict 回填。code_graph 去重判定
（dedupe-check）、goal_task_graph（goal-check）已判定面
未重做。探针只临时目录实证全中。

判定唯一权威 `src/common/graph_value.py`（扩
`summary_error_parts`/`summary_verdict_or_none`，信封委托
failure_value 不另立副本，TS 核心不动）。

真缺陷与修复：
1. 容器 space `str()` repr（含 secret）进 IPC 信封、
   十万字 space 照收。现有界单 token，垃圾读
   `global_legacy`，垃圾 build Space 拒绝。
2. unhashable method 崩、未知 method 原样回吐、裸串
   params 崩、secret 键 params 原样进请求。现全判定
   fail-closed 中性报错，secret 键丢弃。
3. 非映射 response 崩 unwrap、容器 error repr 回吐、
   refusal secret params 骑行。现中性判定，真 TS 拒绝
   仍 typed 带 reason，params 清洗。
4. transport/sidecar 异常原文（含 secret）回吐、垃圾
   信封触达 sidecar、非映射 outcome 崩。现只留类型名，
   垃圾零触达 sidecar，malformed fail-closed。
5. 篡改 verdict 原样回填：非映射崩 `.get`、
   `field_index=-1` 回绕 valid_from、active 负索引崩、
   duplicate_groups 负索引回绕 id、假
   dropped_cross_space（999/`"false"`）。现
   `summary_verdict_or_none` 只认 TS 核真发形状且与探针
   事实一致（gate 动作与事实一致、active/expired 分割
   kept、ranked 为 kept 位置排列、chosen 为 ranked
   有序子集、groups 不交且界内、dropped 等于事实），
   垃圾中性 IntelError fail-closed。

验证：守卫先红 5 后绿 6 passed；窄回归守卫+dedupe+
dual graph_summary 18 passed（`--noconftest` 高载标注，
终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真账号。
