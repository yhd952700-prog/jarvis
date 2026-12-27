# THROTTLE-CHECK 20261227

节流残留面（gateway `rate_limiter`）；rate_value / rate_counting /
proxy_value 已判定面未重做。探针先实证，判定唯一权威
`src/common/throttle_value.py`（时长委托 duration_value、整数率
委托 rate_value、respect_scopes 委托 restart_value.judged_flag）。

真缺陷与修复：
1. 身份超时/排队 env `inf`/`1e308` 永不超时/无界等待。现
   timeout 有界 [0.05, 60] 默认 2s，queue [0, 10] 默认 0.2s。
2. RateLimiter 构造垃圾 capacity/refill 照存、首个桶才崩
   （每请求 500）；max_buckets 垃圾崩构造、bool 读 1；
   `respect_scopes="false"` 真值读尊重 scope（可绕全局预算）。
   现全判定落 shipped 默认，只有真 True 尊重 scope。
3. scopes 裸串逐字拆（admin 降默认桶）、非可迭代崩。现裸串
   一个 scope，垃圾行丢弃。
4. 限流头垃圾 info 崩 429 路径、容器 limit repr（含 secret）
   进响应头、inf reset 崩、Retry-After 天文。现 header_info
   判定，Retry-After 钳 [1, 86400]。
5. path_family / looks_like_jwt / limit_code 垃圾入参崩。现判定。
6. 中间件 paths 裸串逐字拆且 `/` 前缀匹配全部路径、容器
   path 崩 _matches、trusted_proxies 裸串逐字拆、全局
   limit_per_minute 垃圾崩构造 / bool 读 1/min 节流全部。
   现裸串一个条目，垃圾 paths 回落受保护集（配置只能扩
   计量不能取消），垃圾全局限额读 0。

验证：守卫先红后绿 6 passed；回归 ratelimit-sweep +
rate-sweep + 守卫 21 passed（`--noconftest` 高载标注，终态
以 CI 为准）；ruff F,E9 净。

残留：存量坏行不回写不删（Hughes 已批删坏行，须备份+清单+
CI 绿轮，本线未删数据）。未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机。

## 续批 b（登录节流残留面）
探针实证：存量一坏行（text/inf）毒化整表退回空内存计数绕过
节流；未来/inf 时间戳永久锁；垃圾 limit/key 崩预留；429
垃圾 recent/limit 崩/ repr 进头；内存回退垃圾 stamp 崩。
修复扩唯一权威 throttle_value（judged_failure_stamps/key/
limit/keys/rowid），auth 七面接线，坏行跳过不删不回写。
守卫先红 5 后绿，含首批共 11 passed（--noconftest 高载标注）。
