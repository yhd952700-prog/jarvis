# CLOCK-CHECK 2026-12-27

范围：注入时钟残留面。timestamp（env 跳变阈值/epoch 渲染）、
sla/latency/retention/purge/reliability NaN 时钟已覆盖面未重做，
探针先实证。

真缺陷与修复（新唯一权威 `src/common/clock_value.py`，形状委托
timestamp_value；安全面 fail-closed、可用面回落真时钟）：
1. 确认票据垃圾墙钟：NaN 崩 sqlite IntegrityError、字符串/
   不可调用崩 TypeError、bool/负数签发已过期票据假成功。
   现 issue 拒 `clock_invalid`、consume 回 `clock_invalid` 不消费。
2. 观察节流 NaN 单调时钟无限绕过限流（NaN 比较清掉全部事件）；
   `enabled="false"`/`1` 读开启；window NaN/inf、max bool/串照收；
   disable 容器 reason repr 骑行（含敏感字段）。现垃圾时钟回落
   真单调、显式垃圾 now 拒、只有真 True 开启、构造判定、
   reason 清洗。
3. 预热空闲等待 NaN 时钟/参数死循环、活动 `note("x")` 毒化后
   `quiet_seconds` 崩。现参数 clamped_duration 判定、垃圾时钟
   回落真单调、垃圾打点不落、垃圾 now 不宣称静默；步间让出/
   等线程超时同判定。
4. TTL 缓存 NaN 时钟条目永不过期（陈旧永驻）、垃圾时钟崩读；
   ttl bool/容器崩或照收。现回落真单调、倒退/垃圾戳过期、
   ttl 经 bounded_duration 判定。
5. 租约垃圾墙钟 `_now_ms` 崩、NaN/负戳落库。现全部读数走
   `_now()` 判定回落真墙钟。

验证：守卫先红 6 后绿 6；回归 observation/warmup/cache/lease/
limit 56 passed 1 skipped 4 红（tenacity/error_types 缺件既有
环境，--noconftest 高载标注，终态以 CI 为准）；automation
groundwork/batch2/check 合跑 53 passed 20 红，抽单跑通过
（高载/顺序，如实标注）；ruff F,E9 净。

残留：存量坏行只跳过不回写（删数据待 Hughes 批）。
未验：CI 终态、全量 conftest、常驻旧树、真账号
（Hughes 安装后自己接通）、Windows 真机。
