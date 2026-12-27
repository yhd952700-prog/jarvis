# BRIEF-CHECK 2026-12-27（简报核查）

范围：briefing-speech 双引擎契约残留面（envelope/build/
unwrap/client/sidecar）+ tasks 适配 refill/原文 + 播报服务
owner/id/index；daily-brief/morning-briefing（daily-check）、
daily-summary（summary-check-b）、TS 判定核心未重做。
探针先实证。

真缺陷与修复（判定唯一权威 `src/common/brief_value.py`，
委托 `failure_value` 不另立副本）：
1. 容器 space `str()` repr（含 secret）进 IPC 信封、十万字
   space 照收。现只认有界单 token，垃圾读 `global_legacy`。
2. unhashable method 崩、未知 method 原样回吐、裸串 params
   崩、secret 键 params 原样进请求、巨型 space 照收。现全
   判定 fail-closed 中性报错，缺/垃圾 Space 仍
   `MissingSpaceError`。
3. 非映射 response/error 崩 unwrap，容器 error
   name/message repr 回吐。现中性判定，真 TS 拒绝仍 typed
   带 reason。
4. transport/sidecar 异常原文（含 secret）回吐、垃圾信封
   骑行 sidecar、非映射 outcome 崩。现只留类型名，垃圾
   信封零触达 sidecar，malformed fail-closed。
5. 篡改 verdict units 越界崩 IndexError、负数回绕、bool
   读另一字、容器/裸串 units 崩；容器原文 `str()` 化朗读。
   现 units 全判定 fail-closed，原文只认真文本。
6. 播报服务容器 owner 崩 dict 查找、垃圾 index 崩或 bool
   读另一段。现 owner/id/index 全判定，垃圾读无/None。

验证：守卫先红 5 后绿 5 passed；回归守卫+daily-check
14 passed（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净。
残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。
未验：CI 终态、全量 conftest、常驻旧树、真 sidecar 判定、
真 TTS、Windows 真机。
