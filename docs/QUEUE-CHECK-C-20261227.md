# QUEUE-CHECK 20261227 续批 c

范围：队列生产者幂等键残留面——例程触发生产者
（routine_fire_job_key / routine_queue_space_id /
enqueue_routine_fire）+ 提醒键（reminder_job_key /
reminder_key_prefix / reminder_dispatch_key / snooze 入队键）。
queue-check 20261226（FileWriteQueue/Ingest/social_queue/
local_scheduler）与续批 b（PushHub 订阅/受众）、dispatch
判定面已覆盖面未重做，探针先实证。

判定扩唯一权威 `src/common/queue_value.py`：
`judged_queue_identity`（超长读空不截断撞键）/
`judged_queue_job_id` / `judged_queue_version` /
`judged_queue_occurrence`，不建第二权威。合法键逐字不变。

真缺陷与修复：
1. 容器 routine_id/reminder_id/occurrence str() repr
   （含 secret）进 job_key 与 payload 落盘；十万字
   space/occurrence 撑爆键。现身份/时刻判定，垃圾读空段。
2. NaN/inf/bool/天文 occurrence 铸永不触发的幂等键
   （`...:nan`），容器 occurrence float() 崩生产者。
   现 epoch 判定，垃圾读 invalid 段不崩。
3. routine_queue_space_id 非 dict 行崩、容器 space_id
   repr 成 Space 身份骑行队列。现判定，垃圾读全局。
4. enqueue_routine_fire 非 dict 行崩、缺失/容器
   routine_id repr 入队；篡改 scheduler 返回 int() 强转
   冒充真 job id（bool 读 1、float 截断、天文数照收
   假成功）。现垃圾行 fail-closed 零入队，返回只认
   sqlite rowid 带内真整数。
5. reminder version 容器崩 int()、bool 冒充 v1、天文
   版本撑爆键；snooze 入队键绕过 reminder_job_key
   手拼。现版本判定 + snooze 改走唯一键口径。

验证：守卫 tests/test_queue_check_c_20261227.py 先红 5
后绿 6；回归 queue 三批 + queue-producer-space
20 passed，2 红为 tools-venv 缺 croniter 既有环境
（stash 前后同红，--noconftest 高载标注，终态以 CI
为准）；ruff F,E9 净。

残留：存量坏行只清洗不回写不删（Hughes 已批删，须
备份+清单+CI 绿轮，本线未删数据）。reminders 其余
int(record["version"]) 存量行面属 reminder 核查范围，
未在本批动。
未验：CI 终态、全量 conftest、常驻旧树、真调度器
入队、Windows 真机。
