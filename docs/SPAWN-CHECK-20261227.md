# SPAWN-CHECK 20261227 派生核查

范围：派生残留面——后台线程派生（StoppableThreadMixin._spawn_thread）、
委派 spawn 暂停篡改态、Go 引擎进程派生、团队动态扩编增派
（_spawn_member/_acquire_member/team_formation）；launch/terminal/
watch/delegate/chain 已判定面未重做，探针先实证。

真缺陷与修复（新唯一权威 src/common/spawn_value.py）：
1. 非 callable 线程 target 派生即死却报成功（假运行）；容器/空/超长
   线程名照收。现判定名+callable，垃圾不派生报 False。
2. clear_stop="false" 真值清停机事件。现只认真 True。
3. 篡改 _spawn_paused="false"/容器读已暂停。现 is_spawn_paused 与
   登记判定事实只认真 True。
4. 篡改 Go _proc 崩 call/status、篡改 _next_id 崩、不可执行二进制
   裸 PermissionError 带路径骑行。现 Popen 实例判定、序号判定重置、
   派生失败 GoEngineUnavailable 只带类型名。
5. 垃圾 role/pool/队员行崩团队增派与组队实况。现 role 只认
   Role+提示词表、pool 形状重建、候选/实况只认 Agent 行。

验证：守卫先红后绿 6 passed；回归 go-engine+delegation+team-summary
15 passed 4 skipped（--noconftest 高载标注，终态以 CI 为准）；
ruff F,E9 净。
残留：存量坏行只跳过不回写（删数据待 Hughes 批）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真 Go 二进制派生。
