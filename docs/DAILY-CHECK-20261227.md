# DAILY-CHECK 2026-12-27（日报核查）

范围：daily-brief / daily-run / morning-briefing 双引擎契约残留面
（envelope/build/unwrap/client/sidecar/judge）；daily-summary
（summary-check-b 已判定）、TS 判定核心未重做。探针先实证。

真缺陷与修复（判定唯一权威 `src/common/daily_value.py`，
委托 `failure_value` 不另立副本）：
1. 容器 space `str()` repr（含 secret）进 IPC 信封、十万字
   space 照收。现只认有界单 token，垃圾读 `global_legacy`。
2. unhashable method 崩、未知 method 原样回吐、裸串 params
   崩、secret 键 params 原样进请求、巨型 space 照收。现全
   判定 fail-closed 中性报错，缺/垃圾 Space 仍
   `MissingSpaceError`。
3. 非映射 response/error 崩 unwrap，容器 error
   name/message repr 回吐、refusal params secret 骑行。现
   中性判定，真 TS 拒绝仍 typed 带 reason，params 清洗。
4. transport/sidecar 异常原文（含 secret）回吐、垃圾信封
   骑行 sidecar、非映射 outcome 崩。现只留类型名，垃圾
   信封零触达 sidecar，malformed fail-closed；`judge()`
   params 同判定不裸 `dict()`。

验证：守卫先红 9 后绿 9 passed；回归守卫+summary-check-b
14 passed（`--noconftest` 高载标注，终态以 CI 为准）；
dual daily-brief/daily-run/morning-briefing 既有测试在稀疏
树因缺 `src.tasks` 收集红，为既有环境面；ruff F,E9 净。
残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。
未验：CI 终态、全量 conftest、常驻旧树、真 sidecar 判定、
Windows 真机。
