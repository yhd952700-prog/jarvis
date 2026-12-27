# RENEWAL-CHECK 2026-12-27

续期残留面核查。expiry/ttl/lease/token/grant/subscription/
contract/election/lock/coordination/auth-refresh/oauth-refresh
已覆盖面不重做，探针先实证。

## 真缺陷与修复（新唯一权威 `src/common/renewal_value.py`）

1. **老记忆续期 env 超大崩迁移**：`JARVIS_LEGACY_MEMORY_TTL_DAYS=999999999999`
   让续期 `timedelta` OverflowError。现 env 整数文本钳 [1, 3650]，
   垃圾回落默认 30。
2. **垃圾续期跨度假续期**：bool/float/串/容器/负数/0 崩或续到过去
   还计 refreshed。现只认真 int [1, 3650]，垃圾拒绝不改行。
3. **垃圾 tags 骑行**：含 secret 的 dict 等垃圾项原样进重写 tags。
   现只留有界文本标签。
4. **检查点重盖章垃圾身份**：容器崩 sqlite 绑定，bool/float/串 id
   照盖章。现真正 int id + 有界文本 hash + 非负 int count，
   垃圾不盖章。
5. **垃圾 discard seq 删检查点**：bool/串/float/负数照删，容器崩。
   现只认真非负 int，垃圾删零。
6. **陈旧队列垃圾窗假新鲜**：垃圾 max_age/limit/floor 崩，
   NaN max_age 读「无陈旧」续期永不排队。现垃圾窗排全部、
   垃圾 limit 不限、垃圾 floor 读 0，不崩不假新鲜。

## 验证

守卫 `tests/test_renewal_check_guards.py` 先红 6 后绿 6；
回归 verification 16 passed（`--noconftest` 高载标注，
终态以 CI 为准）；ruff F,E9 净；premerge-gate 见 journal。

残留：存量坏行只清洗不回写（删数据待 Hughes 批）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机。
