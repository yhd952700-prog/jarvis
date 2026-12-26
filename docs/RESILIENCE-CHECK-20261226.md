# RESILIENCE-CHECK 2026-12-26

范围：韧性本体判定审计。circuit/failover/loadbalance 已覆盖熔断
本体/hints/端点/begin 半开，bulk-check 已覆盖 Bulkhead 配置/注册表
名，retry sweep 已覆盖延迟有界——不重做；本批查 fallback、
rate_limiter 外壳、retry 残留面、bulkhead 槽释放、config 副本。

新唯一权威 `src/common/resilience_value.py`，探针先实证：

1. **fallback 假值/垃圾开闸**：`use_cache="false"` 真缓存、
   `cache_ttl=nan/inf/"x"` 骑行或迟崩、`cache_max_entries="x"` 崩/
   10^18 无界、`fallbacks="abc"` 逐字、`[42]` 静默跳过、
   `catch_exceptions="x"` 迟崩 TypeError 掩盖原错、裸类迟崩、
   `(KeyboardInterrupt,)` 吞进程信号、list name repr。
   现构造全判定：旗标真 bool、ttl 有限带宽、条目封顶、fallbacks
   只收 callable（裸 callable 规范化）、异常只认 Exception 子类
   （裸类/list 规范化，空拒绝）、name 单行有界；add_fallback
   callable+封顶；非 callable primary 先 TypeError 不掩盖接线错。
2. **缓存 None 假未命中 + 巨键**：缓存值 None 被读未命中走
   default；100k 字参数成 100k 字符键。现哨兵区分命中/值，
   键为长度前缀 sha256 有界；外部 fallbacks 列表拷贝防 widen。
3. **降级链垃圾**：重复/ list 名、非 callable handler、list
   description 全照收无界，KeyboardInterrupt 后 current_level
   陈旧。现名唯一单行、handler callable、description 有界、
   封顶 64，BaseException 清 current 后原样抛。
   FallbackResult/各 Metrics 垃圾读面清洗（计数/时长/source）。
4. **retry 残留**：`jitter="false"` 真抖动、strategy 字符串 repr
   崩/未知静默指数、异常面裸类/list/垃圾迟崩、空异常面静默读
   全部、condition 非 callable 静默不重试/返回 `"false"` 真重试、
   max_retries bool/浮点截断/字符串强转、delay bool/字符串强转、
   config 外部改写 widen、非 callable 目标计失败掩盖、
   KeyboardInterrupt 零记账、`_calculate_delay("x")` 崩。
   现 RetryConfig.__post_init__ 唯一判定（strategy 精确字符串
   规范化、未知拒绝；NaN/inf 延迟回默认既有口径保留；有限钳制
   保留），condition 只认真 True，非 callable 先 TypeError，
   BaseException 记账后原样抛，attempt 判定。
5. **rate_limiter 外壳**：unit 字符串 refill 误读/repr 崩、list
   name repr、rate/burst 1e18 无界、acquire timeout 字符串崩/
   NaN 骑行、tokens 超 burst 永等满超时、acquire 指标逐 poll
   膨胀（一次 acquire 计 4 次请求）、`blocking="false"` 真阻塞、
   config 改写 NaN 迟崩。现 config 构造判定（unit 精确字符串
   规范化、rate/burst 有限封顶、name 单行），timeout 有限带宽，
   tokens 超 burst 先拒绝，一次 acquire 计一次请求，
   blocking 真 bool。
6. **bulkhead 槽泄漏**：KeyboardInterrupt 时 active 槽永不释放
   （max=1 即永久满），非 callable 占槽后崩。现 BaseException
   同释放+记失败，非 callable 先 TypeError 不占槽；注册表封顶
   1000；指标读面清洗。
7. **config 副本统一**：CallDecoratorMixin.config 返回副本
   （circuit-check 口径推广至 bulkhead/retry/rate），外部改写
   不 widen 活体；five14 同一性断言配套更新。

验证：守卫先红 6 后绿 6，见
`tests/test_resilience_check_20261226.py`；终态以 CI 为准。

残留：存量坏行不回写（删数据待 Hughes 批）；fallback 缓存值
本身不深拷贝（调用方契约）；rate 计数判定仍归 limits。
