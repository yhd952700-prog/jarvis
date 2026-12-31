# MASCOT-CHECK 2026-12-26 吉祥物核查登记

范围：14 吉祥物家族分配/本体 00 持有、13 状态引擎事件面、
持久化日志/快照恢复、表现适配、快照 API 员工项。判定收敛
新唯一权威 `src/common/mascot_value.py`（id/epoch/seq/detail
文本/协作名单/payload/detail/activity 形状）；avatar_id 家族
TS 判定、avatar_url 判定（avatar-check）、shape 词表
（profile-check）已查安全未重做。

## 真缺陷与修复
1. **按名授本体 00**：`_assigned_avatar_id` 以名字「贾维斯」
   判 chief，成员同名（显式 member 亦然）创建/迁移即拿本体
   头像冒充 JARVIS。现只认 chief 角色或预建行 id 前缀
   `jarvis-bot-`（与 gateway `_is_prebuilt_bot` 同口径，绝不
   按名）；存量成员持有 00 读面迁移换回家族款；update 降级
   chief→成员同轮换下 00（旧配置不再给 allow_chief 背书）；
   快照 API 成员 00 读空不冒充，archived 假值旗标不误排
   chief，name 非字符串不 str() 化。
2. **Event 形状无判定**：agent/type/task 换行十万字、seq
   10^30（落盘溢出）、timestamp inf/nan/bool/字符串/巨值
   （iso 崩）、payload list 冒充映射/set/object 落盘崩、
   event_id 非字符串 str() 化。现 mascot_value 逐项判定拒绝；
   payload 须 JSON 原生有界映射，日志必能落盘。
3. **detail/activity str() 化无界**：list prompt 存 repr 并
   压过合法 question、20 万字 prompt、5000 协作者 repr、
   step list repr。现字符串-only 有界（prompt/reason 2000、
   step 500），首个合法文本胜出，协作者只留合法 id 去重封顶
   50，裸字符串是一个 id。
4. **import_state 一条坏行整面崩**：顶层 list、next_seq 垃圾/
   负数、seen 裸字符串逐字拆、raw list、坏 state/status、
   detail list、activity 字符串、截止字符串（tick 比较崩）、
   updated inf（iso 崩）、agent 键 str() 化。现逐行判定跳过，
   好行保留，坏截止读 None 不崩 tick。
5. **持久化恢复一条坏行整面崩**：损坏 payload JSON、空
   agent、inf 时间戳、损坏快照/max_seq/meta 垃圾全拖垮
   restore（降级纯内存丢锁定态）。现坏行跳过计数
   `journal_rows_skipped`，坏快照跳过走日志重放，meta 只认
   数字串界内 seq。
6. **表现适配形状崩**：avatar_id list 骑行、activity 字符串
   `.get` 崩、detail list str() 化。现非字符串 avatar 读空、
   activity 只认映射、detail 文本走权威。

## 已查安全未重做
13 状态锁定/聚合/去重窗有界、素材分发与埋点永久关、
avatar_id TS 判定与 chief 写门、上传魔数/验权删文件、
SSE 可见性与 Space 门、boot-v5 14 图内嵌（fix A0/D）。

## 登记残留
- 存量坏事件行/坏快照不回写清洗，恢复面跳过计数。
- custom avatar_id 无 avatar_url 时前端回落口径未动
  （avatar-check 残留同族）。
- 家族默认分配 hash 碰撞（两 Bot 同款）为既有确定性口径，
  创建面选未用款在 UI 层，未改后端分配。
- 常驻旧树未含修复；CI 终态以 ci-watch 同步为准。

验证：新测先红（权威缺失）后绿 6；`--noconftest` 主机
高载如实标注，终态以 CI 为准。
