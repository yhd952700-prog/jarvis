# ROUTINE-CHECK-B 2026-12-27（例行核查续批）

范围：双引擎 routine-config 契约残留面——
`src/dual_engine/routine_config.py` envelope/build/unwrap/
client/sidecar/judge。routine 首批本体判定、cron/queue
已判定面（routines schedule 契约 cron-check-b 已判）不重做；
TS routine-config 核心判定不动。判定扩唯一权威
`src/common/routine_value.py`（judged_routine_space/method/
params、routine_error_parts，委托 `failure_value` 不另立副本）。

## 真缺陷与修复

1. 容器 space `str()` repr（含 secret）进 IPC 信封、天文
   长度照收。现只认有界单 token，垃圾读 `global_legacy`。
2. unhashable method 崩 build、未知 method 原样回吐、裸串
   params 崩、secret 键 params 原样进请求。现判定
   fail-closed 中性报错，secret 键丢弃。
3. 非映射 response/error 崩 unwrap，容器 error name/message
   repr 回吐、拒绝 params secret 骑行。现全判定中性兜底，
   真 TS 拒绝仍 typed 带 reason，params 清洗。
4. transport/sidecar 异常原文（含 secret）回吐、非 callable
   transport、非映射 sidecar outcome 崩、容器
   space/method/params 骑行 sidecar。现只留类型名（typed
   TS 拒绝映射不变），malformed fail-closed，垃圾信封零
   触达 sidecar；`judge()` params 同判定。

## 验证

守卫 `tests/test_routine_check_b_20261227.py` 先红 4 后绿 4；
回归 routine 首批+dual routine-config 在稀疏树因缺
`src.kernels` 等模块红（环境面，与本批无关），终态以 CI
为准（`--noconftest` 高载标注）。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、真 sidecar 判定、Windows 真机。
