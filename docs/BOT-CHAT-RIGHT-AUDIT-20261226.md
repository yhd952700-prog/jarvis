# Created-Bot chat window + right zone audit — 2026-12-26

Hughes asked: after a Bot is created, are its chat window and the right
zone reasonable or not. Read-only true-click audit of fixed-name
workbench (md5 37b0b986, beauty5 batch28), desktop 1280x900 + mobile
390x844, headless Chromium, pageerror 0 both ends. Flow: create first
Bot (CEO 贾维斯) -> auto-enter chat -> click chat toolbar
（会话/搜索消息/导出/共享话题）, suggestions, attach/mic, type+send,
right zone （电脑 tabs/终端/暂停/停止/接管/成果/日志/刷新/全部任务）,
员工资料/分屏对比/打印/派任务， mobile 电脑 drawer.
Evidence: programme workspace `bot-chat-right-20261226/`
(probe/probe2/probe3 json + screenshots). No UI code changed.

## Reasonable (keep)

1. Create -> auto-enter that Bot's independent chat; roster card,
   header （名字/CEO/待命/当前模型）, toast says local-only honestly.
2. Empty chat: one question 想让贾维斯先做什么？ + 3 suggestions +
   3 entries （全部任务/会话记录/成果文件）; suggestion click sends
   and honest no-model reply with 去连接模型 next step, no fake answer.
3. Input row complete: + attach, mic (honestly labelled 未接通）,
   input, 派任务， send; 派任务 opens unified form prefilled 派给谁.
4. Right zone: 贾维斯的工作空间 isolation stated, 电脑/团队电脑 tabs,
   当前员工/权限/审批 three lines, 终端 entry, six keys
   暂停/停止/接管/成果/日志/刷新， 任务/成果/结论证据 honest empty states.
5. 暂停 works locally （已暂停 + 恢复）, 日志/分屏/打印 open honest
   unconnected dialogs; 员工资料 complete （生日/职责/空间/汇报/模型）.
6. Mobile: back, 电脑 drawer entry, 员工资料 reachable; chat input
   row fits.

## Unreasonable (fix list)

### Chat window
1. Header subtitle double dot: `CEO · · 待命 · 当前模型 继承全局默认`
   — empty field leaves `· ·`; mobile truncates to `CEO · 待命 · …`.
2. Toolbar duplication: 会话/搜索消息/导出/共享话题 row duplicates
   empty-state 会话记录（搜索与导出） entry; 导出 also in 打印 dialog.
   Same action, three places.
3. 共享话题 / 搜索消息 / 会话 on an empty, unconnected chat: no
   messages to search/share yet, no reason given — dead-end tools
   before first message.
4. Attach `+` click: no visible change/feedback in unconnected
   state; mic honestly off but `+` silent. One pattern for
   unavailable tools.
5. Suggestion chips disappear after first send with no way back;
   welcome card replaced, fine, but no persistent quick actions.
6. Toast 已创建员工… overlaps chat header subtitle on desktop
   (text behind 员工资料 chips, unreadable while toast shows).

### Right zone
7. Six keys after creation look enabled but 接管/成果/刷新 click =
   no visible change (only stale 未连接后端，未执行 toast from
   earlier 停止）; 停止 also only toasts. Enabled look, dead feel —
   disable with reason or give per-key feedback.
8. 团队电脑 tab click: no visible change, selected state unclear
   when unconnected; two tabs, one screen, no difference shown.
9. Right zone repeats 未连接后端 6+ times （电脑/终端/任务/成果/
   结论证据 + left banner x2). One global state suffices.
10. 全部任务 › leaves chat to task page registry dump (known
    item 11) — right-zone task entry should show this Bot's tasks.
11. 结论证据 card below fold, owner jargon （可信分档/原文摘录）,
    empty in unconnected state; pushes 任务/成果 down.
12. 打印 dialog says `CEO（后端真数据）` while unconnected —
    claims backend data that is not there. Overclaim.
13. 分屏对比 with one Bot: dialog opens then says need 2 employees;
    gate before opening or disable with reason.

### Mobile
14. 电脑 drawer overlaps chat message + input row (drawer bottom
    covers 去连接模型 card, input still visible under it);
    drawer content truncated mid-card, no clear full-height sheet.
15. Mobile header: 电脑 + 员工资料 chips crowd name/status;
    status truncated, model info lost vs desktop.

## Verdict

Skeleton reasonable: create->chat, honest no-model flow, right-zone
isolation + six keys + honest empties. Unreasonable clusters:
duplicate chat tools (2), enabled-looking dead keys (7,8),
未连接 repetition (9), overclaim copy (12), mobile drawer overlap
(14). Fix in UI-owner batches, shape unchanged.
Unverified: connected backend, real model replies, multi-Bot chat
switching, English locale, Windows/GPU, CI terminal.
