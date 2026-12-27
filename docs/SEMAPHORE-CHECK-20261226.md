# SEMAPHORE-CHECK 2026-12-26

范围：信号量/计数残留面。bulkhead（bulk-check）、池/队列有界（pool-sweep）、
限流配额（ratelimit/limit/rate sweep）、ConnectionPool（已判定）未重做。
探针先实证后修，判定归唯一权威 `src/common/semaphore_value.py`。

真缺陷与修复：
1. ExportPool 计数形状：max_workers bool/1.5/NaN/10^9 照收、字符串崩；
   max_queue NaN 比较恒假 = 静默无界队列；max_tasks inf 永不回收。
   现严格整数判定（workers≤64、queue≤100000、tasks≤100000），
   submit 时变异界复判定，NaN 不再解绑队列。
2. ExportPool.run timeout 垃圾：NaN/负数假超时、容器崩、字符串快任务照过。
   现有限正数判定；submit 非 callable 提交前拒绝；shutdown wait 只认 True。
3. AttemptLimiter：limit NaN/bool 照放行、字符串崩、window NaN/inf/负数
   永不过期或全过期、容器 key 崩、None/数字 key 成桶、register 事件
   无界堆积。现垃圾 fail-closed 429、key 单行判定、存量垃圾行清洗、
   每 key 事件≤10000、key 数≤10000。
4. TieredRateLimiter：tier 配置非 dict 崩、bool limit 照过、巨值 limit
   照放行、容器 space/tool repr 成桶、容器 tier 崩、外部变异 tiers
   放宽活限流、allowed="false" bool() 读真。现判定快照、scope 单行
   判定、allowed 只认 True。

验证：守卫先红 7 后绿 7；回归 security_candidate20+load_shed 子集
40 passed（--noconftest 高载标注，终态以 CI 为准）；ruff F,E9 净。

残留：存量坏行读面清洗不回写（删数据待 Hughes 批）。
未验：CI 终态、全量 conftest、常驻旧树、真账号。

## 续批 b（2026-12-27）

范围：信号量残留面——LocalScheduler 并发/队列上限、知识上传
asyncio.Semaphore、双引擎 call-slot 台账、DispatchQueue 篡改上限；
首批 ExportPool/AttemptLimiter/Tiered、dispatch 三批已判定面未重做。
探针只临时目录实证全中，判定扩唯一权威
`src/common/semaphore_value.py`（cap_or_raise/cap_read/
slots_or_default/slot_timeout_or_none/call_slot_ledger）。

真缺陷与修复：
1. LocalScheduler `max_concurrency`/`max_queue` 只查 `<1`：
   bool/1.5/NaN/inf/10^9 照收（NaN slots 比较恒假永不节流）、
   字符串/容器 TypeError 裸崩、env 巨值照收。现构造 exact int
   判定（并发≤1024、队列≤100000），env_failfast_int 加 maximum
   上限 fail-fast；篡改后读面 cap_read 垃圾读建时上限、永不
   放宽（critical_reserve/admission/tick/queue_status 同读面）。
2. 知识上传信号量：全局改 0 永久堵死、NaN/True/巨值照收、
   字符串/None/容器崩、存量假对象/evil 子类照用崩 async with、
   `_value` 放宽到 10^9 无界展开。现槽位判定垃圾回出厂 2
   （上限 64），存量非 exact Semaphore 换真、_value 钳回上限。
3. 双引擎 call-slot 台账：`in_use=-100` 超发越过 48 上限、
   字符串/NaN/bool 崩或永拒、非 set grants 崩、不可哈希 token
   崩、NaN 超时 wait 挂死、release 可驱负。现台账对账
   （真 grants 集大小为真相、垃圾读空）、超时判定垃圾即拒、
   token 可哈希判定、cap 全局判定回 48、cond 篡改重建。
4. DispatchQueue 篡改 `max_concurrency`/`max_queue`：NaN 状态
   原样回吐、字符串 submit/start 崩、巨值放宽。现 cap_read
   读面（submit/start/start_by_id/finish/status），垃圾读建时
   上限、永不放宽，建时 0 保留。

验证：守卫先红 6 后绿 6；窄回归信号量两批+mutex+dispatch
三批 33 passed、本地调度子集 15 passed、scheduler 两批
12 passed（`--noconftest` 高载标注，终态以 CI 为准）；
scheduler_smoke 缺 plugins.cron 收集红为既有环境。

残留：存量坏行不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
