# Create-Bot advanced settings audit — 2026-12-26

Read-only true-click audit of the fixed-name workbench
(`JARVIS-工作台-真后端版.html`, batch27 build). Desktop 1280x900,
headless Chromium, pageerror 0. Evidence (journal + screenshots +
groups.json) in the programme workspace
`create-bot-advanced-audit-20261226/`. No UI code changed.

## What was clicked

First Bot: empty roster -> 创建第一位员工 -> 高级设置 -> all six
groups （职位与空间 / 模型与记忆 / 技能与应用 / 安全与审批 /
协作与通知 / 预算与限制）, each selector menu opened -> 确认创建.
Second Bot: + 创建员工 -> identity default 成员， all six groups,
then switched to 空间负责人 and re-read all six groups. Mobile
390x844 first-Bot create + advanced opened for layout.

## First Bot (CEO) — mostly reasonable

- Name 贾维斯 and duty 管全部空间，向你汇报 prefilled and editable,
  one CEO line, no identity selector, advanced collapsed by
  default. Simple path is name/duty/avatar/confirm. Good.
- 职位与空间 has no controls: all-Spaces, no department. Correct
  for a CEO; the group is explanation only.
- Safe defaults: model 继承全局默认， memory 私有， approval
  重要动作先经你批准 (alternative 全部运行，购买始终问）,
  budget reminder empty = unset.

## Second Bot (lead/member) — mostly reasonable

- Identity selector once at top, CEO已有 noted, default 成员，
  reporting line updates. 职位 prefilled （成员/空间负责人） and
  editable; department shown for members only, hidden for leads.
  Space selector defaults 暂不归属空间 with an honest note when
  no Space exists yet. Confirm disabled with a plain reason until
  name + duty are filled. Good.

## Findings (registered, not fixed in this audit)

1. Duplicate default avatar: first and second Bot both preselect
   智者围巾； the second should default to the next unused avatar.
2. Group names overpromise: 协作与通知 has no notification
   setting; 预算与限制 has only a monthly token reminder (no
   hard cap, and the approved $5/day + $1/task spend defaults are
   not shown); 技能与应用 has only a plugin on/off, no app pick.
3. Collaboration default 同空间员工可协作 does not fit either
   case: the CEO spans all Spaces, and a second Bot defaulting
   to 暂不归属空间 has no same-Space peers yet.
4. No identity differentiation beyond 职位与空间： lead and
   member get identical model/memory/skills/approval/collab/
   budget defaults, including 全部技能默认可用 + plugins on.
   Simple, but a member starts as broad as a lead.
5. Model selector has a single option （继承全局默认） while no
   model is connected, with no hint to connect one first; no
   backup/task model at creation (Model Hub has three roles).
6. The CEO 职位与空间 text shows the generic chain
   成员 → 空间负责人 → CEO → Hughes instead of the CEO's own
   reporting line. The collapsed 高级设置 row shows no default
   summary, so defaults are invisible until opened.
7. 随机名字 on the CEO form can randomise away the prefilled
   贾维斯 name.

## Verdict

Structure and defaults are reasonable for both first and second
Bot: simple path first, six advanced groups, safe approval
default, identity rules honoured. The seven findings above are
polish/consistency items for a later UI-owner batch; none blocks
creation. Unverified: second-Bot Space default when Spaces
already exist, connected-model selector options, live backend
creation, CI terminal state.

## Fix batch (2026-12-26, create-bot-fix)

All seven findings fixed in the create island + host bridge, shape
unchanged: (1) second Bot defaults to next unused avatar via
bridge `usedAvatarIds`; (2) groups renamed to what they hold
（技能与插件 / 协作 / 用量提醒） with an honest spend-cap note;
(3) collaboration defaults to 按名单协作 for CEO / no-Space,
same-Space only when a Space is chosen; (4) member plugins start
off (lead/CEO on, manual choice sticks across identity switches);
(5) single-model state explains connect-first and backup-model
location; (6) reporting line is identity-specific and the
collapsed 高级设置 row shows the default summary; (7) CEO form
has no 随机名字 button. Identity chips also carry a one-line duty
（管空间派活 / 干活汇报） per Hughes screenshot. Guard:
tests/test_create_bot_fix_guards.py.
