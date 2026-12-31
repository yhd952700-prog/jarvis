---
name: general-secretary
description: "通用秘书：把给定的一天日程、任务与提醒整理成按时间排序的日程表、冲突与逾期清单和今日焦点（只按输入算，不联网、不读日历）。"
version: 1.0.0
author: Jarvis
source_tier: own
category: general
capabilities: []
allowed-tools: []
permissions:
  env: [JARVIS_SKILL_PARAMS]
  network: false
  filesystem: none
runtime:
  entrypoints:
    - id: brief
      interpreter: python
      script: scripts/brief.py
      stdin: json
      result: json
      cwd: workspace
metadata:
  live_requirements: "真机跑通需：日历与任务数据须经各服务商连接器接入 Hughes 账号后传入本技能；本技能脚本本身不联网、不读日历，只按输入计算。"
---

# 通用秘书（general-secretary）

把给定的一天日程、任务与提醒，整理成一份当日简报：按时间排序的日程表、
重叠日程冲突、逾期任务与今日焦点前 3。
只根据给定的数据算，绝不编日程、绝不冒充已联网读日历。

## 步骤

1. 读入输入：日期 `date`、日程 `events`、任务 `tasks`、提醒 `reminders`。
2. 日程表：按 `start`（HH:MM 字符串比较）升序排列；相同时按 `end`、标题排。
3. 冲突：任意两场日程，后一场 `start` < 前一场 `end` 即重叠，列出重叠时段。
4. 逾期：任务 `due` < `date` 且 `status` 不是 `done`，即逾期。
5. 今日焦点：取未完成任务前 3 名——先逾期、再今天到期、再未来到期；
   同组内按优先级 high > medium > low，再按 `due`、标题排。
6. 输出单份 JSON 简报，并写明数据来源是输入给定。

## 输入（entrypoint `brief`，stdin JSON）

```json
{
  "date": "2026-12-09",
  "events": [
    {"title": "晨会", "start": "09:00", "end": "09:30", "attendees": ["小王"]},
    {"title": "项目评审", "start": "09:15", "end": "10:00"}
  ],
  "tasks": [
    {"title": "交周报", "priority": "high", "due": "2026-12-08", "status": "todo"}
  ],
  "reminders": [
    {"text": "带伞", "time": "08:00"}
  ]
}
```

## 输出（stdout JSON）

`{skill, version, date, data_source, agenda: [{title, start, end, attendees}], conflicts: [{event_a, event_b, overlap_start, overlap_end}], overdue: [{title, priority, due, status}], focus: [{title, priority, due, status}], reminders: [{text, time}], summary}`

## 工具调用（Bot 真机执行时）

- 日历与任务数据由 Bot 在真机上经各服务商连接器读取后，以同样 JSON 喂给本技能 `brief` 入口；连接器未接入时只能用已给的数据跑简报，不能现读日历。
- 本技能脚本本身不联网、不读盘、不写盘，只算数。

## 验收口径

- 日程表严格按 `start` 升序；重叠判定只看 `start < 对方 end`，首尾相接（前一场 `end` 等于后一场 `start`）不算冲突。
- 逾期只认 `due < date` 且未完成；已完成（`status` 为 `done`）的任务不进逾期、不进焦点。
- 焦点恰好前 3 名：逾期优先于今天到期，今天到期优先于未来到期；同组内优先级 high > medium > low。
- 空日程/空任务不报错，输出空列表；非法输入（缺日期、时间不是 HH:MM、结束不晚于开始）返回 `{"status": "failed", ...}` 且 exit 1。
- 输出写明数据来源是输入给定；无输入数据时绝不编造日程或任务。

## 事实依据（改动须主线裁定）

- 本技能的全部判定规则（排序、重叠、逾期、焦点顺序）由本技能定义，不依赖任何外部事实；输入数据本身由调用方负责真实性。
- 时间只用 HH:MM 字符串比较，不涉及时区换算；跨时区的日程须由调用方先换算成同一时区再传入。

## 真机所需

- 日历数据：须经日历服务商连接器接入 Hughes 账号后传入；未接入时本技能无法现读日历，只能用已给的数据跑简报。
- 任务数据：须经任务服务商连接器接入 Hughes 账号后传入；同上。
- 简报本身不花钱；连接器的账号接入与授权由 Hughes 在真机上另行完成，不在本技能内。
