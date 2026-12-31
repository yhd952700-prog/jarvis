# 常驻网关观察读数 2026-12-23

- 旧常驻网关 e23-soak（127.0.0.1:9051）跑旧树 df22c441e，无 api_usage，观察从未启动，不是零调用证据。
- integration 新代码首起失败真缺陷：`from error_types import ...` 裸导入 10 处，模块不存在，网关 ModuleNotFoundError 起不来。已补 `src/common/error_types.py` 唯一权威（ProviderError/ProviderEmptyResponseError）并改全部导入，守卫测试 3 passed。
- 修复后隔离实例（127.0.0.1:19052，隔离数据根 jarvis-2.0-programme/resident-obs-20261223/data）观察库建库：observation_started_at=1798031269.148（2026-12-23T13:07:49Z），api_usage_counts 0 行；legacy-console 账本同起 hits 全 0。管理员端点未授权 401（fail-closed 正常）。口径：零行只表示窗内未见登记面调用，不构成删除授权；B28 epoch=2026-12-23T12:54:22Z，gate 只计 epoch 后调用。
- 裸启动实例两次被杀（OOM、会话回收 SIGTERM），观察库在盘不归零。2026-12-23 改受监管常驻，三层：①仓库 process_supervisor（--name resident-obs-gateway）监管子进程，死亡自动重启并写 death-reports；②setsid 独立会话拉起（PPID=1），启动会话回收不牵连；③cron 看门狗 jarvis-resident-gateway-watchdog-15m 每 15 分钟跑幂等 ensure 脚本（resident-obs-20261223/ensure-resident-gateway.sh，flock 防重、健康路径 /v1/health），supervisor 本体死亡时拉回。
- 实测（integration 9d2bc263c）：ensure 拉起后 /v1/health 与 /v1/ready 均 200，api-usage 未授权 401；ensure 复跑 healthy 不重复拉起；kill -9 子进程后 supervisor 约 15 秒自动恢复 200 并落死亡报告。观察起点与计数跨重启保留（started_at 不变、counts 仍 0 行）。
- 未验：管理员授权 gate 读数（须授权后取）、Windows 真机、全量回归/CI。
