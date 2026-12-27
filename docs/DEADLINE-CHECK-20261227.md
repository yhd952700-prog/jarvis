# DEADLINE-CHECK 20261227
截止残留面核查：workflow agent 截止、gateway _await_settled、RSS 拉取总时限、
本机证明 IPC 截止、GDPR 数据主体请求截止推导。timeout/clock/ttl/lease/
heartbeat/scheduler/atomic_write 已覆盖面不重做。
新唯一权威 src/common/deadline_value.py（委托 timestamp/clock 判定）：
wait_seconds_or_default / monotonic_deadline / wall_deadline /
epoch_deadline_or_none / derived_epoch_deadline。
真缺陷：int(timeout) NaN/inf 崩、1e308 天文截止；max(0,timeout) 串/容器崩、
inf 永等；RSS/IPC 同类；GDPR 容器 submitted_at 崩、容器/"false"/inf
deadline 照存永不逾期。现垃圾读安全默认/回落墙钟推导，截止有界有限。
守卫 tests/test_deadline_check_20261227.py 先红后绿 5 passed。
回归 deadline+timeout+compliance 15 passed 1 红为 sparse 树缺 sidecar
既有环境（stash 前后同证，--noconftest 高载标注，CI 终态为准）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机。存量坏行不回写待 Hughes 批。

## 续批 b（2026-12-27）
范围：双引擎 breach-window 契约（envelope/build/unwrap/transport/
sidecar + numeric_fact）、合规 breach 期限 verdict 适配、global_legacy
认领期限/可见/cutoff verdict、合规 registry upcoming deadlines 呈现；
首批 workflow/gateway/RSS/IPC/GDPR 请求面不重做，探针先实证。
判定扩唯一权威 src/common/deadline_value.py（信封/方法/params/错误
委托 failure_value）：judged_deadline_space/method/params、
deadline_error_parts、deadline_flag、computed_deadline_or_none、
epoch_us_or_none、upcoming_deadline_row。
真缺陷：容器 space repr（含 secret）进 IPC 信封、天文长度照收；
unhashable method/裸串 params 崩、secret params 原样进请求；非映射
response/error 崩、容器 error repr 回吐；transport/sidecar 异常原文
回吐、非 callable 崩、非映射 outcome 崩、垃圾信封触达 sidecar；
numeric_fact 天文 int OverflowError。breach verdict 篡改崩整表、
use_computed="false" 假计算、容器/"inf"/"nan" 计算期限照存永不逾期、
within="false" 假窗口内、unhashable breach_id 崩。global_legacy
deadline_us/cutoff_us 容器/天文/串/bool/float 崩或截断成假期限、
visible="false" 假可见、容器 space 假认领、垃圾 now 崩。registry
一坏 gap 行毒化 dashboard/report、NaN/inf/天文 target_date 与容器
description/severity 骑行前端。现全判定 fail-closed，垃圾信封零触达
sidecar，错误中性零回吐；非有限计算期限不再落存（构造 fail-closed，
记录入口本就清洗 nan detected_at）。
守卫 tests/test_deadline_check_b_20261227.py 先红 5 后绿 5 passed。
回归 deadline 首批+本批+breach-window+global-legacy+compliance
17 passed，6 红 stash 前后同红为 sparse 树缺 sidecar 既有环境
（--noconftest 高载标注，CI 终态为准）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真 sidecar
判定。存量坏行只跳过/清洗不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。
