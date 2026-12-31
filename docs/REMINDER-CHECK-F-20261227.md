# REMINDER-CHECK-F 2026-12-27（续批 f）

范围：reminder 残留 exact/secret/无界形状；a gateway/store、b reminder-time、
c reminders-cli、d settings verdict/input 已判定面未重做，e 两次被拦无代码。
探针只临时目录先实证全中。判定仍归唯一权威 `src/common/reminder_value.py`
（secret 形委托 `session_value.secret_shaped_text`）。

## 真缺陷与修复
1. evil 子类钩子：str 子类 strip 造 ack、int 子类比较钩子造 snooze/limit/
   hour/epoch/lead 照收，evil-eq repeat_kind 原样骑行，evil list/dict
   迭代/get 造投递名单与存量行。现全 exact 类型。
2. secret/隐形骑行：secret 形 id/space/status/created_at/last_fired_at/
   last_error 与额外键原样进读面，bidi 标题照收。现身份 secret 形拒绝、
   标题隐形拒绝、存量行白名单列、status 合法集、时间字段真判定、
   last_error 审计面 secret 形读空。主人正文 secret 形保留（内容口径）。
3. 无界/垃圾回吐：巨填充标题整段扫描、投递/Space 名单整表物化、
   limit 垃圾 default 原样回吐、阿拉伯数字静默解析分钟。现原始长度
   先判、islice 有界扫描、default 判定、ASCII 数字。

## 验证
守卫 `tests/test_reminder_check_f_20261227.py` 先红 5 后绿 5 passed
（`--noconftest` 高载标注，终态以 CI 为准）；ruff F,E9 净；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+清单+CI 绿轮）。
未验：CI 终态、全量 conftest、常驻旧树、Windows 真机、真账号。
