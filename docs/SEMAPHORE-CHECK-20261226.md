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
