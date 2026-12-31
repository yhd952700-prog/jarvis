# CHUNK-CHECK 2026-12-27（分片核查续批）

范围：双引擎 batch chunking 适配层 envelope/build/unwrap/
client/sidecar/judge 残留面。chunk 记录形状（20261226）、
分片适配入口（chunking-check）、knowledge_chunk 已判定
适配、TS 判定核心均不重做。判定扩唯一权威
`src/common/chunking_value.py`，委托 `failure_value`
不另立副本。

## 真缺陷与修复

1. 容器 space `str()` repr（含 secret）进 IPC 信封、
   十万字 space 照收。现只认有界单 token，垃圾信封读
   `global_legacy`，垃圾 build Space 仍 `MissingSpaceError`。
2. unhashable method 崩、未知 method 原样回吐、裸串
   params 崩、secret 键 params 原样进请求。现全判定
   fail-closed 中性报错，secret 键丢弃。
3. 非映射 response/error 崩 unwrap，容器 error
   name/message repr 回吐、拒绝 params secret 骑行。
   现中性判定，真 TS 拒绝仍 typed 带 reason，params 清洗。
4. transport/sidecar 异常原文（含 secret）回吐、垃圾
   信封触达 sidecar、非映射 outcome 崩。现只留类型名，
   垃圾零触达 sidecar，malformed fail-closed。

## 验证

守卫 `tests/test_chunk_check_20261227.py` 先红 6 后绿 6；
回归 chunk 两批+dual chunking+more-itertools 等价
97 passed / 1 红为 stash 对照既有环境红
（`--noconftest` 高载标注，终态以 CI 为准）；
ruff F,E9 净。

## 登记残留

- 存量坏行不回写不删（Hughes 已批删，须备份+清单+
  CI 绿轮，本线未删数据）。
- 如实未验：CI 终态、全量 conftest、常驻旧树、
  真 sidecar 判定、Windows 真机。
