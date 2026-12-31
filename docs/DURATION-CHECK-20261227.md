# DURATION-CHECK 2026-12-27

范围：双引擎时长契约残留面（`duration_value_judgement`
envelope/build/unwrap/transport/sidecar/judge）+
`duration_value._judge` verdict 篡改面。duration-sweep
20261226 已判定面（env/retention/lease/TTL/interval 调用方）
未重做，探针先实证。

真缺陷与修复（判定扩唯一权威 `src/common/duration_value.py`：
judged_duration_space/method/params、duration_error_parts，
委托 `failure_value` 不另立副本）：

1. 容器 space `str()` repr（含 secret）进 IPC 信封、天文长度
   照收。现只认有界单 token，垃圾读 global_legacy。
2. unhashable method 崩 build、未知 method 回吐、裸串 params
   崩、secret 键 params 原样进请求。现判定 fail-closed
   中性报错，secret 键丢弃。
3. 非映射 response/error 崩 unwrap，容器 error name/message
   repr 回吐、拒绝 params secret 骑行。现全判定中性兜底，
   真拒绝仍 typed。
4. transport/sidecar 异常原文（含 secret）回吐、非 callable
   transport、非映射 sidecar outcome 崩、容器
   space/method/params 骑行 sidecar。现只留类型名，
   malformed fail-closed，垃圾信封零触达 sidecar。
5. 篡改 verdict：duration="inf"/"nan"/"1e999"/负数/天文数
   照收成真时长。现 verdict 只认有限且在判定界内（或调用方
   自身安全 default），垃圾 fail-closed 读 None/default。

验证：守卫 `tests/test_duration_check_20261227.py` 先红 6
后绿 6 passed；回归 dual-engine duration + duration-sweep
17 passed，11 红 stash 前后同红为稀疏树既有环境
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行只清洗不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）；builtin add_days 天数判定
仍残留（本机导入环境残缺未实证，不冒充已修）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、
真 sidecar 判定。
