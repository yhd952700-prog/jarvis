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
