# VERDICT-CHECK 2026-12-27

判定残留面：双引擎 verification verdict 适配层
（envelope/build/unwrap/client/sidecar）；TS 判定核心与
verification 适配层 result/criteria 处理未重做，探针先实证。

## 真缺陷与修复

判定唯一权威 `src/common/verdict_value.py`
（委托 `failure_value`，不另立副本）。

1. 容器 space `str()` repr（含 secret）进 IPC 信封、十万字
   space 照收。现只认有界单 token，垃圾信封读
   `global_legacy`，垃圾 build Space 仍 `MissingSpaceError`。
2. unhashable method 崩、未知 method 原样回吐、裸串 params
   崩、secret 键 params 原样进请求。现全判定 fail-closed
   中性报错，secret 键丢弃。
3. 非映射 response/error 崩 unwrap，容器 error
   name/message repr 回吐。现中性判定，真 TS 拒绝仍 typed
   带 reason。
4. transport/sidecar 异常原文（含 secret）回吐、垃圾信封
   触达 sidecar、非映射 outcome 崩。现只留类型名，垃圾
   零触达，malformed fail-closed。

## 验证

守卫 `tests/test_verdict_check_20261227.py` 先红 3 后绿
3 passed（`--noconftest` 高载标注，终态以 CI 为准）；
dual verdict 套件 3 红为稀疏树缺 `src.ai` 既有环境
（stash 对照同红）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、真 sidecar 判定、Windows 真机。
