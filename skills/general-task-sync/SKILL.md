---
name: general-task-sync
description: "跨任务源合并任务清单：按归一化标题去重，状态或截止日期不一致时列冲突并给出建议，不联网、不回写。"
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
    - id: sync
      interpreter: python
      script: scripts/sync.py
      stdin: json
      result: json
      cwd: workspace
metadata:
  live_requirements: "真机跑通需：各任务源的实时同步需各服务商连接器 + Hughes 账号；本技能脚本本身只合并已给的任务列表，不联网、不回写任何服务商。"
---

# 跨任务源同步（general-task-sync）

把多个任务来源（待办清单、日历任务、项目看板等）各自给出的任务列表，
合并成一份去重后的标准任务清单。只合并给定的列表；绝不冒充已联网同步、
绝不回写任何服务商。

## 步骤

1. 读入各来源的任务列表：每条须有来源名（`provider`）、任务 id、标题、
   状态；可带 `updated_at`（最后更新时间）与 `due`（截止日期）。
2. 归一化标题：去首尾空白、压缩连续空白为单个空格、全部小写。
   归一化后相同的标题视为同一任务，合并为一条标准任务。
3. 合并：标准任务保留各来源的 id 映射（`providers: {来源名: 原 id}`）；
   状态与截止日期取各方一致的值；`updated_at` 取各方最新者。
4. 冲突：同一标题在不同来源的状态或截止日期不同时，不静默取胜——
   进 `conflicts`，列出各方的原值，并按 `updated_at` 最新者给出
   `suggestion`（标注为建议，需人工确认）。
5. 汇总：`summary` 给出各来源任务数、合并后任务数、冲突数、
   仅单来源的任务数。

## 输入（entrypoint `sync`，stdin JSON）

```json
{
  "sources": [
    {"provider": "Todoist", "tasks": [
      {"id": "t1", "title": "Buy  milk", "status": "todo",
       "updated_at": "2026-12-08T10:00:00Z", "due": "2026-12-10"}
    ]},
    {"provider": "Google Tasks", "tasks": [
      {"id": "g7", "title": "buy milk", "status": "done",
       "updated_at": "2026-12-09T09:00:00Z", "due": "2026-12-10"}
    ]}
  ]
}
```

## 输出（stdout JSON）

`{skill, version, tasks: [{title, normalized_title, status, due, updated_at, providers, has_conflict}], conflicts: [{title, normalized_title, fields, values, suggestion}], summary: {per_source, total_input, merged, conflicts, single_source}}`

- `tasks` 按归一化标题排序；`conflicts` 同样按归一化标题排序。
- 冲突的 `suggestion` 只含建议值与来源，不自动覆盖任何来源。
- 空来源列表（`"sources": []`）合法：返回空任务列表与全零汇总，不报错。

## 工具调用（Bot 真机执行时）

- 各任务源的实时拉取由各服务商的连接器完成（见“真机所需”），
  拉到的列表以同样 JSON 喂给本技能 `sync` 入口。
- 本技能脚本本身不联网、不读盘、不写盘，只做合并与冲突判定。
- 合并结果若要写回某一来源，须由人工确认建议值后另行操作，
  不在本技能内。

## 验收口径

- 归一化三条规则逐项正确：首尾空白去掉、连续空白压缩、小写化；
  大小写或空白不同但归一化相同的标题必须合并为一条。
- 合并后的每条标准任务保留全部来源的 id 映射，缺来源即不合格。
- 状态或截止日期任一不同即进 `conflicts`，列出各方原值；
  `suggestion` 必须是 `updated_at` 最新一方的状态与截止日期，
  并标注为建议；绝不静默取胜。
- 各方一致的任务不进 `conflicts`；仅单来源的任务原样保留并计入
  `summary.single_source`。
- 空来源列表返回空结果、exit 0；非法输入（`sources` 不是列表、
  来源缺名、任务缺 id/标题/状态）返回 `{"status": "failed", ...}`、
  exit 1。

## 事实依据（改动须主线裁定）

- 归一化与合并规则由本技能定义（见“步骤”第 2–4 条），不依赖
  任何外部事实；规则改动须主线裁定。
- 冲突建议以 `updated_at` 为准，是本技能的约定，不是任何
  服务商的官方语义；各服务商的字段含义以其连接器文档为准。

## 真机所需

- 各任务源的实时同步需各服务商连接器 + Hughes 账号；
  无连接器或无账号时，只能用已给的任务列表跑合并，不能现拉实时任务。
- 合并本身不花钱；把建议值写回服务商不在本技能内，须人工确认后另行操作。
