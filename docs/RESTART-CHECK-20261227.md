# RESTART-CHECK 2026-12-27

范围：重启残留面——巡检拉起护栏/默认拉起、桌面修复重启（换端口/改目录/数据库恢复）、桌面壳重启旗标、双引擎重启干净围栏/取消形状；stop/cancel/watch/reload/supervisor 已覆盖面不重做。探针先实证，新唯一权威 `src/common/restart_value.py`。

## 真缺陷与修复
1. 巡检护栏：裸串 restarts 逐字拆单字、垃圾时刻/容器骑行 TS 核心、recent_restarts 裸串拆字写回、probation 容器照送、window=inf/max="3"/backoff 负数照送。现时刻表判定、垃圾 probation 读最严 probation、窗口/上限/退避判定、回包非 dict fail-closed；急停旗标/升级通报/退避秒数只认真形状。
2. 默认拉起：篡改 `_task="alive"` 崩 `.done()`。现 callable+真 False 才算活，垃圾任务不崩、stopped 态照清标记拉起。
3. 桌面修复假重启：`start()` 返回 `"false"` 照报 ok、`restart="false"` 照停照起、`is_running()="false"` 照停、`requested=True` 读端口 1、容器 requested 崩、NaN timeout 照送、容器 last_error/base_url 骑行 summary/证据。现全判定：真 True 才成功/才重启、真端口、超时判定回默认、错误/地址有界文本。
4. 桌面壳旗标：`_closing="false"` 挡重启、`_restart_after_stop="false"` 停后误拉起。现重启/开机/停止入口旗标只认真 True，垃圾重启旗标停后清零。
5. 双引擎干净围栏：`pid="123"` 照过、缺字段 KeyError、非 dict 崩、容器 orphan repr（含 secret）进错误。现状态形状判定，垃圾读不干净中性报错；重启取消形状垃圾 fail-closed 放弃结果（子进程保持）。

## 验证
- 守卫 `tests/test_restart_check_guards.py` 先红后绿 7 passed。
- 回归 desktop repair 15 passed，3 红 stash 前后同红（sparse 树缺静态资产，既有环境）；bot_patrol/stop-dual 红因 sparse 树缺 sidecar 入口，既有环境（--noconftest 高载标注，终态以 CI 为准）。

残留：存量坏行只清洗不回写（删数据待 Hughes 批）。如实未验：CI 终态、全量 conftest、常驻旧树、Windows 真机重启、真 sidecar 拉起。

## 续批 b（2026-12-27）
范围：自愈重启结果/探针、网关健康重启旗标、sidecar 手动重启端点、sidecar 健康分类；首批巡检/桌面/干净围栏不重做。判定扩唯一权威 `src/common/restart_value.py`（state_label/count/outcome_ok）。
1. 自愈假重启：restart 返回 "false"/{ok:False}/None/{state:failed} 全报 restarted；抛错 restart_error 不进条目。现 outcome 判定，垃圾 restart_failed + restart_error 类型名呈现（复探不覆盖）。
2. 自愈探针：sidecar 容器 state repr（含 secret）进 detail、emergency_stopped="false" 把 failed 掩成 degraded、非 dict 崩；supervised 同类。现全判定，垃圾 unknown/down 如实。
3. sidecar 健康分类：容器 state/probe_failures 崩、orphaned 裸串拆字、"false" 旗标真值、status spread 可覆盖分类字段。现全判定，分类字段胜出，needs_manual_restart 只认真 True。
4. 网关健康：needs_manual_restart/emergency/restart_required bool("false") 读 True。现只认真 True，非 dict sidecar 降级不崩。
5. 手动重启端点：垃圾/failed 结果照报 ok True、异常原文（含 secret）进 detail。现 outcome 不确认 503 中性文案，异常只记类型名。
守卫 `tests/test_restart_check_b_20261227.py` 先红 5 后绿 7 passed（--noconftest 高载标注，端点池单飞由 cb3 守卫覆盖、本守卫直调逻辑）；存量坏行不删（Hughes 已批删，须备份+清单+CI 绿轮）。未验：CI 终态/全量 conftest/常驻旧树/Windows 真机/真 sidecar 重启。
