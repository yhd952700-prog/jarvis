# STORAGE-CHECK 2026-12-27

范围：存储残留面（`src/storage/backends.py` + `src/integrations/storage.py`）；
cache/ttl/backup/restore 已覆盖面不重做。探针先实证。

## 真缺陷与修复（新唯一权威 `src/common/storage_value.py`）

1. **一行坏数据清空整库**：JSON 加载一条非 dict 行崩 `from_dict`，整库读空；
   容器 key/tags、垃圾时间戳原样骑行。现逐行判定跳过坏行、信封 key 胜出、
   tags 只认文本→文本、时间戳判定。
2. **不可序列化毒化**：`put(object())` 先入内存后保存崩，之后每次保存都崩。
   现入店前 JSON 可序列化判定拒绝；entry tags 不再被 put 丢弃。
3. **容器键崩读**：get/contains/delete 不可哈希键裸 TypeError，put 容器键照存。
   现读面垃圾读空、写面人话拒绝不回吐。
4. **TTL 包装可伪造**：内存后端 dict 包装，用户 dict 带 `__ttl_wrapper__`/`expiry`
   被当包装解包/过期。现私有 `_TtlWrapper` 类，用户 dict 只是数据。
5. **工厂回吐+假广告**：未知 backend type 回吐垃圾原文（含敏感字段）；
   enum 广告 sqlalchemy 但工厂不建。现错误文案中性、诚实失败。
6. **仓库过滤假装**：`Repository.list(filters)` 忽略过滤返回全部，内存值崩
   `is_expired`。现 key/tags 过滤真过滤、未知过滤 fail-closed、内存条目归一。
7. **统计率垃圾**：负数/NaN 利用率与命中率 >1。现计数判定、率钳 [0,1]。
8. **ORM 残留**：`get_active` 用 `not column`（非 SQL 否定）；limit/offset
   float/字符串截断照收；`list_recent_spans` limit 不钳；`update` 任意属性
   setattr；`create_batch` 裸串逐字拆；provider/model/plugin/user 容器身份
   进 SQL 崩；usage_count 垃圾崩。现全判定 fail-closed。

## 验证

守卫 `tests/test_storage_check_guards.py` 先红后绿（ORM 两例本地 venv 缺
sqlalchemy 跳过，CI 终态为准）；回归见 journal。存量坏行只跳过不回写
（删数据待 Hughes 批）。未验：CI 终态、全量 conftest、常驻旧树、Windows 真机。
