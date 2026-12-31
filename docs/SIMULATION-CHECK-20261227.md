# SIMULATION-CHECK 20261227（推演核查续批）

范围：混沌演练双引擎适配 envelope/build/unwrap/client/sidecar/judge +
调用方 verdict 回填（`_check`/`_scenario`/report）；simulation
20261226 模拟 provider、scenario/twin/causal 已判定面未重做，探针
只临时目录、假 secret 先实证全中。判定扩唯一权威
`src/common/simulation_value.py`（信封委托 `failure_value` 不另立
副本，TS 核心不动）；既有 simulation 形状函数改 exact 类型，evil
子类钩子不跑。

真缺陷与修复：
1. 容器 space repr（含 secret）进 IPC 信封、十万字 space 照收。
   现有界单 token，垃圾读 `global_legacy`，垃圾 build Space 拒绝。
2. unhashable method 崩、未知 method 原样回吐、裸串 params 崩、
   secret 键 params 原样进请求。现全判定 fail-closed 中性报错，
   secret 键丢弃。
3. 非映射 response 崩 unwrap、容器 error repr 回吐、refusal
   secret params 骑行。现中性判定，真 TS 拒绝仍 typed 带 reason
   （只认 TS reason 集），params 清洗。
4. transport/sidecar 异常原文回吐、垃圾信封触达 sidecar、非映射
   outcome 崩。现只留类型名，垃圾零触达 sidecar，malformed
   fail-closed。
5. verdict 回填未判定：假 `ok` 放行已被事实拒绝的演练检查、未知
   failure KeyError、非映射 verdict 崩、scenario
   `error_keep=99999`/`duration_ms=-5`/evil detail_source、report
   假 counts/tier。现 `chaos_verdict_or_none` 只认 TS 核真发形状
   且与事实一致（check ok/failure/error_kind、scenario
   status/source/keep/duration、report counts/tier 对账），垃圾
   中性 contract 拒绝 fail-closed，不吞成 failed 场景。

验证：守卫先红 5 后绿；窄回归见 journal（`--noconftest` 高载
标注，终态以 CI 为准）。存量坏行不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真账号。
