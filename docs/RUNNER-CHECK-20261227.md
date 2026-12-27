# runner-check 20261227

Hughes令收尾不许挂：旧 runner-check claim
`3d11a8904bba4413` 心跳停滞 3 小时以上、journal 与
worktree 均不在，判定 stale 释放转移，本线重新 claim
同 key bind 收尾。

范围：双引擎 code-runner judgement 适配残留面
envelope/build/unwrap/client/sidecar/judge；桌面网关
_runner（shutdown-check 已判定）、沙箱执行、TS 判定
核心未重做，探针先实证。

真缺陷与修复（判定唯一权威 `src/common/runner_value.py`，
委托 `failure_value`）：
1. 容器 space repr（含 secret）进 IPC 信封、十万字
   space 照收。现只认有界单 token，垃圾信封读
   `global_legacy`，垃圾 build Space 仍
   `MissingSpaceError`。
2. unhashable method 崩、未知 method 原样回吐、裸串
   params 崩、secret 键 params 原样进请求。现全判定
   fail-closed 中性报错，secret 键丢弃，真 typed 事实
   （phase/int value 行）保活。
3. 非映射 response/error 崩 unwrap，容器 error
   name/message repr 回吐、拒绝 params secret 骑行。
   现中性判定，真 TS 拒绝仍 typed 带 reason，params
   清洗。
4. transport/sidecar 异常原文（含 secret）回吐、垃圾
   信封触达 sidecar 构造、非映射 outcome 崩。现只留
   类型名，垃圾零触达 sidecar，malformed fail-closed。
5. `judge()` 裸串 params 崩、非映射 verdict 回调用方
   崩。现 params 同判定不裸 `dict()`，verdict 须映射。

验证：守卫先红 4 后绿 4 passed；回归 runner+dual
code-runner+anomaly 13 passed（`--noconftest` 高载标注，
终态以 CI 为准）。

残留：存量坏行不回写不删（Hughes 已批删，须备份+
清单，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、真 sidecar 判定、Windows 真机。
