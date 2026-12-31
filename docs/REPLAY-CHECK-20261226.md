# REPLAY-CHECK 20261226

回放残留面核查（automation-check 已覆盖重建路径清洗、
episode-check 已覆盖情景回放，未重做；探针先实证）。

新唯一权威 `src/common/replay_value.py`，通用判定委托
automation/memory 权威，敏感键剥离委托 memory_value。

真缺陷与修复：
1. ReplayStep/SessionReplay 直构垃圾骑行/崩面：裸串
   stages 逐字拆、容器 action/target、banana sha/result/
   reversibility、NaN 时间、token params 全照存；
   steps="abc" derive 崩。现直构同判定、to_dict 变异后
   清洗、steps 只认 ReplayStep。
2. AuditReplay limit 垃圾照传 store、chain_verified=
   "false" 警告面真值读（与判定不一致）、params 内
   token/approval_id 骑行。现 limit 只认真正整数、
   警告与判定同口径、params 敏感键剥离。
3. Evolution replay 容器 approver 折叠 ok=True token
   骑行、裸串 history 逐字计数、容器 observed 照存。
   现 approver/observed 判定、history 只认行表、
   APPROVED/APPLIED 无 approver 不 ok。
4. Ops replay_task 容器 task_id repr、容器事件字段
   token 骑行、裸串 events 逐字拆、垃圾 verdict steps
   崩。现 id/行字段判定、verdict steps 判定、count
   与实际步数一致。

验证：守卫先红 5 后绿 5；回归 automation-check +
automation-batch2 + evolution + s34-ops 合计 93 passed
（--noconftest 高载标注，终态以 CI 为准）。
如实未验：CI 终态、全量 conftest、常驻旧树、真审计库
回放。存量坏行不回写（删数据待 Hughes 批）。
