# TRIGGER-CHECK 2026-12-26（触发器核查）

范围：例程邮件/日历触发器配置形状与轮询面
（`validate_trigger_config`、`poll_email_triggers`、
`poll_calendar_triggers`）。触发配置内容判定（邮件关键词至少
一个、日历 mode 词表、分钟 0–10080）归 TS routine-config
核心；workflow 触发器归 workflow-check（`workflow_value`）；
cron/tick 定时归 cron-check 与 TS tick-trigger 核心，本批不
重做。新唯一权威 `src/common/trigger_value.py` 只判形状，
文本安全委托 `draft_value`。规范形状口径：非字符串/控制
格式字符/超界拒绝或跳过，绝不 `str()` 化成合法；存量垃圾
配置读作无有效配置、本轮不触发（fail-closed），不崩整轮
轮询。

## 已查安全未重做

- 触发配置内容判定 TS 核心 fail-closed（mode 词表、分钟界、
  邮件至少一条件）；触发去重原子认领 `claim_trigger_fire`
  与全局暂停（routine-check）；邮件两道开关与未接通如实
  回报；workflow/cron/tick 触发面既有判定。

## 真缺陷与修复

1. **关键词 `str()` 化落盘**：`validate_trigger_config` 把
   list 关键词存成 repr `"['boss']"`、int 存成 `"123"`，
   轮询按 repr 字面匹配。现关键词只认单行文字 ≤200，
   非法 422；TS 至少一条件判定不变。
2. **存量垃圾配置崩整轮轮询**：`trigger_config` 存量为
   list 时邮件轮询 `AttributeError` 整轮崩；存量 list
   关键词按 repr 命中发件人。现非 dict 配置读无有效配置、
   坏关键词读空、无有效关键词不触发。
3. **未知日历 mode 冒充 on_create**：存量
   `mode="whenever"` 落 else 分支按事件新建触发。现 mode
   只认词表，未知/非 dict 配置本轮不触发；缺失 mode 保留
   历史默认 before_start。
4. **分钟垃圾崩/无界**：存量 `minutes_before="abc"` 崩
   `int()` 整轮，`99999999` 无界放大到期窗口，bool/负数
   照收。现严格整数 0–10080（与 TS 界一致），坏值不触发。
5. **轮询输入形状**：邮件行非 dict 崩、list id/发件人
   `str()` 化成 repr 参与匹配与去重键；日历事件 list
   id/title、字符串 start 崩或骑行。现逐行判定跳过坏行，
   id/标题单行有界、start 必须 datetime；消息/事件每轮
   上限 500，Gmail `max_results` 钳 1–50。

## 验证

- 新测 `tests/test_trigger_check_20261226.py` 先红 4 后绿 4
  （`--noconftest` 主机高载如实标注，终态以 CI 为准）。
- 回归见 journal。

## 登记残留

- 存量坏配置行不回写清洗（读面已 fail-closed，删数据待
  Hughes 批）；主人改配置即恢复。
- 邮件正文匹配仍在截断后正文（50k）上做，超长正文尾部
  关键词可能漏命中——有界优先，登记在案。

## 续批 j（2026-12-28）

范围：触发器残留新形状；首批/workflow a–i 已判定面不重做，
探针只临时目录先实证全中。判定仍归唯一权威
`src/common/trigger_value.py`（身份/标注/空格 token 委托
mascot、影子键/词委托 retention `shadow_word`，不另立
副本），`src/tasks/routines.py` 只接线。24 家嘲讽按 Hughes
令常开到变态真狠，本批还账点：影子 mode/配置键读幻影、
标注/空格 token 关键词照存照匹配、第二身份 id 与标注
sender/subject/title 照骑、evil 容器崩轮询、垃圾前缀藏真行。

### 真缺陷与修复

1. **影子 mode/配置键静默忽略**：`【on_create】`/
   `on_cre4te`/`account:on_create` mode 读 None 永不触发、
   写面 422；`【sender_contains】` 关键词被忽略；
   `【minutes_before】:30` 回落默认 15 按错窗口触发；
   exact 旁影子重复第二数据集被忽略。现影子拼写同字段/
   同词判定（写面 mode 归一真词），冲突重复 fail-closed
   不触发。
2. **标注/空格 token 关键词照存照匹配**：`my pin is 1234`/
   `teacher account:alice`/`team nu11`/`magiclink<值>`
   写面照收、存量照匹配。现关键词拒绝（写面 422、存量
   不触发）；`token count 5`/`bank account explained`/
   `password manager notes` 散文保留。
3. **第二身份 id、标注文本照骑**：`teacher account:alice`/
   `【m1】`/`alice•bob`/`account:m1`/`nu11` 照作消息/事件
   id 与裸去重身份并存，标注 sender/subject/title 照进
   run reason。现 id 按 mascot 身份判定、sender/subject/
   received/title 标注/空格 token 拒绝整行，影子行键同
   字段判定、冲突拒绝；裸邮箱/Alice Smith/token count
   散文保留，正文/摘要仍只作匹配内容。
4. **evil 容器崩轮询**：evil dict `get` 崩消息/配置判定、
   evil 事件 property 崩日历轮询。现 exact dict、属性
   读取 fail-closed 跳过。
5. **垃圾前缀藏真行**：500 条垃圾消息/事件吃光扫描切片，
   真行永不触发。现便宜垃圾不吃判定预算（判定行封顶
   500、examined 有界 10000）。

### 验证

- 守卫 `tests/test_trigger_check_j_20261228.py` 探针先实证
  全中后绿 4 passed；窄回归见 journal（`--noconftest`
  高载标注，终态以 CI 为准）；tests 零删除。
- 残留：存量坏行读面拒绝不回写不删（Hughes 已批删，须
  备份+清单+CI 绿轮，本批未删数据）。部署注意：上述
  拼写今后读真词/拒绝，标注关键词与标注 sender/subject
  的存量例程/邮件今后不触发须改配置。未验：CI 终态、
  全量 conftest、常驻旧树、真 Gmail/日历账号、Windows
  真机。
