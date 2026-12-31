# THREAD-CHECK-C 2026-12-27

范围：线索残留影子/隐形/一致性形状；thread 首批/b、chat a–e、
participant a–c、human a–d 已判定面未重做，探针只临时目录先
实证全中。判定仍归唯一权威 `src/common/chat_value.py`
（参与者身份委托 `human_value.judged_participant_id`）。

## 真缺陷与修复

1. **标题组合标记拆分 secret/无实质**：`sk-<组合标记><token>`
   绕 exact 脱敏进标题，纯组合标记/纯标点标题照存。现去标记
   compact 同判，标签须字母/数字/符号实质（★/café/中文保留）。
2. **全角保留拼写冒充**：`ｒｏｌｅ：admin`、`＿＿unassigned＿＿`
   照作 Bot/owner。现保留判定 NFKC 折叠同判。
3. **NBSP 主体看不见自己话题**：owner 判定折叠 NBSP/多空格，
   可见集保留原拼写，list/get 双双缺席。现可见集同规范化
   （`shared_visible_principals`），存量 NBSP/多空格 owner
   进候选扫描。
4. **存量消息影子词/幽灵 Bot**：kind/role 影子拼写
   （event+ZWSP、EVENT）读 message/空，非参与者幽灵 Bot
   消息照署名。现规范词读真值，幽灵署名清洗为空。
5. **未来行挤占列表**：列表 SQL 界 2100 与视图界 now+300
   不一致，明日行挤占 LIMIT、真实行被挤出。现同界。
   updated_at 早于 created_at 现不早于创建呈现。
6. **幽灵 active 交接编造**：active_bot 非参与者时事件写
   「从「」交接」。现无来源句式，不编造空 Bot。

## 验证

守卫 `tests/test_thread_check_c_20261227.py` 先红 6 后绿
6 passed；窄回归 thread 首批/b/c+chat-e+participant-c+
human-d+share **42 passed**（`--noconftest` 高载标注，终态
以 CI 为准）；ruff F,E9 净；tests 零删除。

残留：存量坏行读面清洗不回写不删（Hughes 已批删，须备份+
清单+CI 绿轮，本线未删数据）。未验：CI 终态、全量
conftest、常驻旧树、Windows 真机、真账号。
