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
