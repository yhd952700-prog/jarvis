# BENCHMARK-CHECK 20261227

基准核查续批：l10k 基准双引擎契约残留面（envelope/build/
unwrap/client/sidecar）。首批 CLI 基准判定、eval 批 benchmark
judgement client/sidecar、sizing 计数已判定面未重做，TS 判定
核心不动，探针先实证。

## 真缺陷与修复（判定扩唯一权威 `src/common/benchmark_value.py`）

`judged_l10k_space/method/params`、`l10k_error_parts` 委托
`failure_value`，不另立副本。

1. 容器 space `str()` repr（含 secret）进 IPC 信封、十万字
   space 照收。现只认有界单 token，垃圾读 `global_legacy`；
   build 缺/垃圾 Space 仍 `MissingSpaceError`。
2. unhashable method 裸崩、未知 method 原样回吐、裸串 params
   裸崩、secret 键 params 原样进请求。现全判定 fail-closed
   中性报错，secret 键丢弃。
3. 非映射 response/error 裸崩 unwrap，容器 error name/message
   repr 回吐。现中性判定，真 TS 拒绝仍 typed 带 reason。
4. transport/sidecar 异常原文（含 secret）回吐、垃圾信封触达
   sidecar、非映射 outcome 裸崩。现只留类型名，垃圾信封零
   触达 sidecar，malformed fail-closed；拒绝 message 有界。

## 验证

守卫先红 6 后绿 6；回归守卫+首批+dual l10k+dual benchmark
judgement 共 20 passed（`--noconftest` 高载标注，终态以 CI
为准）；ruff F,E9 与 premerge-gate 见 journal。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI
绿轮，本线未删数据）。未验：CI 终态、全量 conftest、常驻
旧树、真 sidecar 判定、Windows 真机。
