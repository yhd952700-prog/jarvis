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

## 续批 b（2026-12-27）

范围：花费残留面——Key 花费判定回填（`evaluate_key` verdict/账本 cost 事实/标识）+ Key 状态面形状（`key_status_payload`/`key_spend`）；spend 首批 usage-spend 适配、budget a-f、cost a-d、key_usage 账本已判定面未重做，探针只临时目录先实证。

真缺陷与修复（判定扩唯一权威 `src/common/spend_value.py`）：
1. **篡改 verdict 崩出 fail-closed**：limit verdict `cost="x"` 在 try 外 `float()` 崩，两路由调用方异常即放行。现 verdict 只认 TS 真发形状并与 staged facts 精确对账，垃圾读不可用拦截、零落盘。
2. **未达上限照停用**：below-cap/NaN cost、cap/period 篡改、`transition="false"` 全照 block 并持久化 `limit_exceeded`。现 cost/cap/period/transition 全对账（cost>=cap、transition 与状态一致），垃圾零写入。
3. **verdict 与事实不符照回**：active 读 revoked、revoked 读 allow、有 cap 一段读 allow、额外 secret 键骑行。现全对账拒绝。
4. **垃圾标识读不限**：容器 config/model `str()` repr 查无行读放行。现 exact 有界文本，垃圾 fail-closed 拦截；空标识旧口径保留。
5. **账本 cost 事实垃圾**：容器/bool/负数/Inf cost 照 `float()` 进核心或崩。现 exact 有限非负或 None（未知价不作 0），垃圾不可用拦截。
6. **状态面 secret 骑行/假状态**：容器 name/provider/model/spend 原样回吐，`api_key_set="false"` 读有 Key、`verified="false"` 读已验证。现全判定，垃圾花费读 unknown/0、假值串读 missing。

验证：守卫先红 5 后绿 7 passed；窄回归守卫+dual key-limit 18 passed（同跑 s3_3 onboarding 5 红为 `--noconftest` 无隔离状态污染、存量配置计数，非本线）、旧 spend 守卫+spend_gate+本守卫 19 passed（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号/真 Key。
