---
name: general-meeting-notes
description: "会议纪要：按逐字稿做标记抽取，出决议、待办、待确认问题与统计（只抽取、不编造、不转写音频）。"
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
    - id: minutes
      interpreter: python
      script: scripts/minutes.py
      stdin: json
      result: json
      cwd: workspace
metadata:
  live_requirements: "真机跑通需：音频转写需语音 STT 能力（本技能不转写音频，只处理已给的逐字稿）；语义级纪要（归纳、判断、改写）需模型调用。"
---

# 会议纪要（general-meeting-notes）

给一段会议逐字稿，走完"标记抽取 → 结构化纪要"的链路。
只根据给定的逐字稿做标记抽取，逐字摘出；绝不编造发言内容、绝不冒充已转写音频。

## 步骤

1. 读入逐字稿：每条须有发言人 `speaker` 与原文 `text`；另可带会议标题 `title`、日期 `date`、参会人 `attendees`。
2. 决议抽取：文本含"决定 / 决议 / 通过 / 同意 / 就这么定"等标记的行，逐字摘入 `decisions`；只由"通过 / 同意"匹配的行标 `low_confidence: true`。
3. 待办抽取：文本含"负责 / 去做 / 完成 / 截止 / 之前 / 下周"等动作标记的行，摘入 `action_items`；负责人取行内点名的人（参会人名单内），无点名取发言人；`due` 取行内出现的日期表达式（如 12月15日 / 下周三 / 明天），无则为 `null`；只由"之前 / 下周"匹配的行标 `low_confidence: true`。
4. 待确认问题抽取：以"？"结尾，或含"吗 / 是否 / 需确认 / 待定"的行，摘入 `open_questions`；不以"？"结尾的行标 `low_confidence: true`。
5. 统计：`summary` 给发言人数、发言条数、决议数、待办数、问题数。
6. 诚实边界：低置信度抽取项一律标 `low_confidence`，请人工复核；语义级理解（归纳、判断、改写、消歧）不在本技能内，输出 `notes` 会写明需模型调用。

## 输入（entrypoint `minutes`，stdin JSON）

```json
{
  "title": "下季度产品发布计划讨论会",
  "date": "2026-12-09",
  "attendees": ["主持人", "李明", "王芳", "陈强", "小张"],
  "transcript": [
    {"speaker": "李明", "text": "决定：新品发布会定在12月20日举行，场地就这么定在会议中心。"},
    {"speaker": "王芳", "text": "我负责联系场地和供应商，12月15日之前完成确认。"},
    {"speaker": "王芳", "text": "预算是否需要再增加？目前的费用可能不够。"}
  ]
}
```

## 输出（stdout JSON）

`{skill, version, title, date, attendees, decisions: [{speaker, text, low_confidence}], action_items: [{speaker, owner, text, due, low_confidence}], open_questions: [{speaker, text, low_confidence}], summary: {speaker_count, turn_count, decision_count, action_item_count, open_question_count}, notes}`

## 工具调用（Bot 真机执行时）

- 音频转写：语音 STT 能力先把录音转成逐字稿，再以同样 JSON 喂给本技能 `minutes` 入口；本技能本身不碰音频、不转写。
- 语义级纪要（归纳、判断、改写、消歧）：需模型调用，不在本脚本内；调用方把模型产出与本技能抽取结果并列呈现，并注明哪部分是模型生成。
- 本技能脚本本身不联网、不读盘、不写盘，只做标记抽取。

## 验收口径

- 决议、待办、待确认问题三类各至少 1 条的逐字稿：三类计数与逐字摘出全部正确，待办的负责人与日期与原文一致。
- 弱标记行（只由"通过 / 同意"匹配的决议、只由"之前 / 下周"匹配的待办、不以"？"结尾的问题）一律标 `low_confidence: true`。
- 空逐字稿不报错：三类列表为空，全部计数为 0。
- 非法输入（`transcript` 不是列表、条目缺字符串 `text`）打 `{"status": "failed", ...}` 并 exit 1。
- 输出只含逐字稿原文的摘句，不出现逐字稿里没有的发言内容。

## 事实依据（改动须主线裁定）

- 标记词表与抽取规则以 `scripts/minutes.py` 为准；摘句逐字抄原文，不改写、不归纳。
- 本技能不做音频转写、不做语义理解；这两项能力边界见"真机所需"，改动须主线裁定。

## 真机所需

- 音频转写需语音 STT 能力：无 STT 时只能处理已给的逐字稿，不能直接吃录音。
- 语义级纪要需模型调用：归纳、判断、改写、消歧都不在本脚本内，须另行调用模型并注明模型生成部分。
- 标记抽取本身不花钱、不联网、不写盘；低置信度项请人工复核后再采用。
