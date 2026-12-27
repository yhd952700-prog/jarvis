# SPEND-CHECK 2026-12-27

范围：双引擎 usage-spend 适配残留面 envelope/build/unwrap/client/sidecar + judge 入参/回填；budget a-e、economy、billing、metering、usage、cost 已判定面未重做，探针只临时目录先实证。

真缺陷与修复（判定唯一权威 `src/common/spend_value.py`，委托 `failure_value` 不另立副本）：
1. 容器 space `str()` repr（含 secret）进 IPC 信封、十万字 space 照收。现只认有界单 token，垃圾信封读 `global_legacy`，垃圾 build Space 仍 `MissingSpaceError`。
2. unhashable method 崩、未知 method 原样回吐、裸串 params 崩、secret 键 params 原样进请求。现全判定 fail-closed 中性报错，secret 键丢弃。
3. 非映射 response/error 崩 unwrap，容器 error name/message repr 回吐。现中性判定，真 TS 拒绝仍 typed 带 reason，params 清洗。
4. transport/sidecar 异常原文（含 secret）回吐、垃圾信封触达 sidecar、非映射 outcome 崩。现只留类型名，垃圾零触达 sidecar，malformed fail-closed。
5. 篡改 verdict 原样解码：容器 calls、cost_complete="false"、负 unpriced、容器/未知 error、越界分组 index、evil pricing_status。现只认 TS 核真发形状（计数真 int、tokens/money 规范串、complete 与 unpriced/cost 一致、index 在界内不重复、status 只认 priced/unknown_price 且与 complete 一致），垃圾中性 RuntimeError。
6. judge 入参裸串/dict char/keys 迭代崩、容器 model/assignee/status/created_at `str()` repr 回填、裸串 open_set 子串匹配。现行序列判定中性 ValueError、回填键只认有界真文本、open_set 只认集合/列表。
7. 转换错误消息带原值（float/int literal、evil row get）进 IPC/回吐。现只留已知转换前缀或中性文案，错误类保活。

验证：守卫先红 5 后绿 6 passed；窄回归守卫+dual usage_spend+spend_gate 16 passed（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
