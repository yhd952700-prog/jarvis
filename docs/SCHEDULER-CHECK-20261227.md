# SCHEDULER-CHECK 2026-12-27（排程核查）

范围：排程残留面——工作流调度器（`src/workflow/scheduler.py`
构造/tick/事件触发/订阅）、托管宿主（`src/tasks/scheduler_host.py`
根路径/停机超时/租约预检/握手预算）。cron 例程、workflow store、
LocalScheduler enqueue、worker 入口已覆盖面未重做，探针先实证。

新唯一权威 `src/common/scheduler_value.py`（原语委托
supervisor/workflow/worker 判定）。

## 真缺陷与修复

1. **假开**：`autostart="false"` 真值照起调度线程；
   定义 `enabled="false"` 的流程 tick/事件照触发。现 autostart
   只认真 True，enabled 只认真 True/1。
2. **间隔垃圾**：容器/字符串 interval 构造崩、Inf 拍间隔睡死。
   现有限正数封顶 3600、最小 1 秒、垃圾回默认 5 秒。
3. **坏行崩整轮**：due trigger 缺键 KeyError 饿死其余触发；
   容器 owner_account_id 原样进 start_run。现坏行只跳过本条，
   身份/键/类型全判定，垃圾 owner 读空。
4. **事件过滤 repr 冒充**：容器 filters 值 str() 化比较，
   payload 传 repr 字符串即匹配触发；payload 非 dict 崩。
   现过滤只认标量、config/payload 必须 dict、事件名判定。
   事件触发补 space_id（与 tick 同口径，原缺失）。
5. **订阅无界**：容器事件名 repr 订阅、subscribed 集合无界长。
   现事件名判定、封顶 1000；总线 payload 容器不骑行进 inputs。
6. **宿主根/超时垃圾**：容器 root 构造/claim 崩 TypeError；
   stop_timeout Inf 停机挂死、字符串照存。现根路径判定拒绝
   ValueError、超时有限封顶垃圾回默认；start(loop=垃圾)
   回 False+start_error 不崩。
7. **租约预检双跑口**：`held_by_self="false"` 真值读成自己持有
   直接放行（双宿主双跑）；status 非 dict 崩；owner 容器 repr
   进让位原因。现 held_by_self 只认真 True、status 必须 dict、
   owner/expires 判定不回吐。
8. **握手预算无上界**：env 总预算/次数无封顶可等到天荒地老。
   现总预算封顶 3600 秒、次数封顶 10。

## 验证

守卫 `tests/test_scheduler_check_20261227.py` 先红 7 后绿 7；
ruff F,E9 净。回归 workflow/cron/host/next-slice 在稀疏树
`--noconftest` 下多红，根因实证为双引擎 sidecar 不可用致
`bounded_duration(300)` fail-closed（LocalScheduler 构造即拒），
非本批面，终态以 CI 为准。

## 残留

存量坏行只跳过不回写（删数据待 Hughes 批）。未验：CI 终态、
全量 conftest、常驻旧树、真账号/真流程触发。
