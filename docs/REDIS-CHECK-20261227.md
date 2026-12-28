# REDIS-CHECK 2026-12-27

范围：redis 残留 exact/secret/无界形状。cache-check-b 已判定 redis 缓存层
（secret 前缀/重复键 NaN/无界载荷/url 超时垃圾/redact query secret）、
lease-check 三批已判定面未重做；探针只临时目录先实证全中。判定归唯一权威
`src/common/cache_value.py`（URL/脱敏/glob 字面/ping）+
`src/common/lease_value.py`（Lua 应答/存量行/caps/holder），严格 JSON
委托 `atomic_value`。

## 真缺陷与修复

1. **连接错误回吐 DSN 与异常原文**：`RedisLease.connect` 把完整 URL
   （含密码）与异常文本拼进错误；`_run/_get/force_new_era/count_live`
   同样回吐异常原文（secret 可骑行）。现 URL 只回脱敏形
   （userinfo 全遮、query/fragment 剥）、异常只报类型名；
   `"false"` ping 不再读连接成功。
2. **URL 形状无判定**：垃圾/file URL 照进 `from_url`（缓存层与租约层）。
   现只认 exact 有界 `redis/rediss/unix` 且主机必填，中性拒绝；
   旧 `_redact_url` 保留用户名，secret 形用户名照骑——现委托
   `cache_value.redacted_redis_url` 唯一权威。
3. **Lua 应答 int() 强转**：垃圾应答崩 acquire/validate/consume、
   `True`/`"1"` 读持租约、负/巨令牌照封、垃圾 status 照收。
   现 exact 应答形状判定（flag 只认 int 0/1、令牌 1..2^63-1、
   status 与 flag 一致），垃圾 fail-closed 抛
   `CoordinationUnavailableError`。
4. **存量行崩/骑行**：epoch/era 垃圾崩 `current()`、caps 裸串逐字拆/
   dict 取键/嵌套/secret/10 万条照收、secret/bidi/空 holder 照呈现、
   pttl 垃圾崩/巨值造远期过期。现存量行全判定，毒行读 free、
   caps 严格 JSON list + 判定名、pttl 有界。
5. **count_live glob 注入与无界扫描**：prefix=`*` 扫全库、容器
   prefix 造 pattern、evil 键计数、20 万键无界扫。现 prefix 字面
   转义 + exact 前缀复核、扫描封顶 100000、consumed 键不计
   （与 etcd 面一致）。
6. **缓存层残留**：put evil dict/list 钩子造值、深嵌套
   RecursionError 崩；prefix glob 字符使 stats 数到他人键；
   ping 假值照读可用且探针 client 不关。现 put 走 exact plain
   JSON（atomic 权威）、clear/stats glob 字面 + 字面前缀复核、
   ping 只认 True/PONG、探针 client 必关。

## 验证

守卫 `tests/test_redis_check_20261227.py` 先红 5 后绿 5；窄回归
守卫+cache-check-b+cache 首批+lease-check-c 20 passed、
coordination Redis 子集 12 passed/10 skipped、multitier
49 passed/2 红（本地缺 redis 包，stash 基线同红已核）
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；
tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+
CI 绿轮，本线未删数据）。如实未验：CI 终态、全量 conftest、
常驻旧树、Windows 真机、真 redis 服务。
