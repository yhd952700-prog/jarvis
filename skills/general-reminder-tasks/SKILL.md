---
name: general-reminder-tasks
description: "把一句话提醒解析成带截止时间的任务：中文时间表达 → 日期/时间与重复周期（只解析、不真的定时触发）。"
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
    - id: remind
      interpreter: python
      script: scripts/remind.py
      stdin: json
      result: json
      cwd: workspace
metadata:
  live_requirements: "真机跑通需：提醒到时触发需真机调度器能力（系统定时任务或提醒服务）；本技能只解析时间表达、不真的定时触发，到时提醒由调度器按 task.due 执行。"
---

# 提醒即任务（general-reminder-tasks）

把一句话提醒解析成一个带截止时间的任务：中文时间表达 → 日期/时间与重复周期。
只解析，不真的定时触发；到时提醒由真机调度器执行。

## 步骤

1. 读入一句话提醒 `text` 与可选参考时间 `now`（ISO 日期或日期时间；缺省为当天）。
2. 从句中找出时间表达：相对日期（今天/明天/后天/大后天/N 天后）、下周X（下周一至下周日）、重复（每天/每周X/每月X日）、时刻（上午/下午/晚上 + H 点 / H 点半 / H 点 M 分 / HH:MM）、偏移（N 小时后/N 分钟后）。
3. 算出截止时间 `due`：有日期无时刻时只给 ISO 日期；有时刻时给 ISO 日期时间；重复类取从 `now` 起的下一次出现（时刻已过则顺延一天/一周/一月）。
4. 去掉时间表达后的剩余文本即任务标题 `title`；重复规则写入 `recurrence`（none/daily/weekly/monthly + detail）；原文原样写入 `source_text`。
5. 时间表达无法解析时不猜：`due` 为 null，`needs_clarification` 列出缺什么（没说哪天/没说几点/没说上午还是下午/没说星期几/没说几号）。

## 输入（entrypoint `remind`，stdin JSON）

```json
{
  "text": "明天下午 3 点开会",
  "now": "2026-12-09T07:00:00"
}
```

`now` 可省略；省略时用脚本运行当天的日期与时间。`now` 只接受 ISO 日期或日期时间字符串。

## 输出（stdout JSON）

`{skill, version, task: {title, due, recurrence: {type, detail}, source_text, needs_clarification}, summary}`

- `due`：ISO 日期（无时刻成分时，如 "2026-12-10"）或 ISO 日期时间（有时刻成分时，如 "2026-12-10T15:00:00"）；无法解析时为 null。
- `recurrence.type`：none/daily/weekly/monthly；`detail`：daily 为 {time}（如有时刻），weekly 为 {weekday（0=周一）, weekday_name, time}，monthly 为 {day, time}，none 时为 null。
- `needs_clarification`：空列表表示无需澄清；非空时逐条列出缺失项。

## 工具调用（Bot 真机执行时）

- 本技能脚本本身不联网、不读盘、不写盘，只解析文本。
- 真机收到本技能输出后，把 `task` 交给调度器（系统定时任务或提醒服务），由调度器在 `due` 到时触发提醒；`recurrence` 不为 none 时按规则排下一次。

## 验收口径

- "明天下午 3 点开会"（now 2026-12-09T07:00）→ due "2026-12-10T15:00:00"，recurrence none，title "开会"。
- "每天早上 8 点吃药"（同上）→ due "2026-12-09T08:00:00"，recurrence daily；若 now 已过 8 点则顺延到次日 08:00。
- "下周一交报告"（同上）→ due "2026-12-14"，recurrence none，title "交报告"。
- "3 天后提醒我"（同上）→ due "2026-12-12"，recurrence none。
- 无时间表达（如"开会"）→ due 为 null，needs_clarification 非空。
- 模糊表达绝不猜："明天 3 点开会"（无上午/下午）→ due 为 null，needs_clarification 含"没说上午还是下午"；"下周交报告"（无星期几）→ due 为 null，含"没说星期几"。
- 非法输入（text 为空/非字符串、now 非 ISO）→ stdout 为 {"status": "failed", ...} 且 exit 1。

## 事实依据

- 解析规则来自中文常用时间表达本身（今天/明天/后天/大后天/下周X/每天/每周X/每月X日/上午·下午·晚上 + 几点/几点半/几点几分/HH:MM/N 天后/N 小时后），不依赖任何外部日历、账本或业务口径。
- 星期定义：周一为一周之首（weekday 0=周一，6=周日）；"下周X"指下一周的星期X，今天是周一时"下周一"为 7 天后，不是今天。
- 固定 `now` 的 fixture 即为确定性期望值的依据；`now` 缺省时以脚本运行当天为准。

## 真机所需

- 提醒到时触发需真机调度器能力（系统定时任务、提醒服务或常驻调度进程）；本技能只解析时间表达，不真的定时触发。
- 无调度器时，本技能只能产出带 `due` 的任务，不能保证到时提醒。
- 解析本身不花钱、不联网、不写盘。
