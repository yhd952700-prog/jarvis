# All-system reasonable / unreasonable audit — 2026-12-26

Hughes asked: not only create-Bot — every place, what is reasonable
and what is not. Read-only true-click audit of fixed-name workbench
(boot-v5 build, md5 fce11ab1 at audit start), desktop 1280x900 +
mobile 390x844, headless Chromium, pageerror 0 both ends.
Clicked: home, menu + 工作/日历/组织架构/连接模型/设置， work tabs
任务/例行/记忆/知识/文件与成果， apps tabs 连接应用/聊天工具/技能，
settings 通用/员工/权限/保险库/用量， popups 空间/搜索/通知/应用/创建，
mobile same set. Evidence: programme workspace
`all-reasonable-20261226/` (39 files, screenshots + JSON).
Create-Bot detail: `docs/CREATE-BOT-ADVANCED-AUDIT-20261226.md`.
No UI code changed; fixes belong to the workbench-ui owner line,
shape unchanged, horizontal comparison per Hughes 2026-12-26 rule.

## Reasonable (keep)

1. Three zones + bottom menu/notify/apps; menu five entries
   工作/日历/组织架构/连接模型/设置， one level, plain names.
2. Empty-roster home: one clear next step 创建第一位员工， CEO
   explanation in one line, honest 未连接后端，数字不是真数据.
3. Create first Bot (CEO): name/duty prefilled, no identity
   selector, advanced collapsed, safe defaults. Second Bot:
   identity once, CEO已有 noted, department members only.
4. Approval default 重要动作先经你批准 everywhere it appears;
   exception list （对外发送/付款/合同/Key 始终先问） stated plainly.
5. No fake data: unconnected surfaces say so instead of inventing
   numbers; unbuilt capabilities （短视频/直播/作曲/混音） honestly
   labelled 未建 with triggers, no fake buttons.
6. Settings search + five plain groups; theme/language/date/
   timezone rows with descriptions; usage page empty state honest.
7. Notification popup unified size, empty state short; space
   popup shows employee count; global search reachable Ctrl/K.
8. Mobile bottom bar labels readable; mobile menu full-width
   rows 44px; create dialog fits mobile width.

## Unreasonable (fix list, by window)

### Home / shell
1. Desktop bottom-bar labels 菜单/通知/应用 are clipped at the
   viewport bottom edge (icon row y843 h44, label below fold);
   mobile labels are fine. Same-class bars must match.
2. Welcome steps 1 创建 CEO / 2 连接模型 / 3 派第一个任务 look
   like three clickable pills, but only step 2 is a button;
   1 and 3 are dead pills. Make all three act or none look tappable.
3. 连接本机后端 pill: full-width bar, tiny left-aligned text,
   reads as a banner not a button; below it a second near-identical
   未连接后端 banner. Two stacked warnings for one fact.
4. Right computer zone: 暂停/停止/接管/成果/日志/刷新 all faint
   disabled with no reason; 刷新 should work or say why not.
   Current-employee/permission/approval three lines repeat
   settings content on an empty roster.
5. Left roster empty state + org chain card （你→CEO→负责人→成员）
   duplicates the org page chain; home already explains CEO.
6. Boot animation carries tech text 后端暂不可达 · 仍将打开工作台
   inside the pretty family scene; owner-facing boot should say
   plain words or nothing.

### Menu / popups
7. Desktop menu popup is a tall white board, five items in top
   half, bottom half empty. Size to content like notify/apps.
8. Global search actions duplicate synonyms: 创建 Bot and
   新建员工 side by side; 派任务/终端/日志 offered with no
   employee existing. Hide or disable with reason until usable.
9. Space popup: 全部空间 0 位员工 with a check mark and
   ＋ 建空间 before any CEO exists — building a Space before
   the CEO who manages Spaces is backwards order.
10. Notify empty state 暂无通知 has no next step (e.g. where
    approvals will appear / notification settings link).

### Work （任务/日历/例行/记忆/知识/文件）
11. 任务 page: below the task list it dumps 审批中心/智能辅助/
    经营工具/技术工具 registry cards (privacy budget, rate
    limit, CRDT, Alembic, OTel, chaos drills...). Owner came
    to dispatch work; engineering registry does not belong
    under tasks. Same dumping under 日历 （办公工具/生活工具）
    and 文件与成果 （创作/音乐工具 + 未建登记）.
12. Registry copy is engineer jargon for the owner:
    入口登记面/唯一权威/Hermes 有界层/差分隐私预算. Plain words
    or move to an advanced/ops corner.
13. 文件与成果 offers 添加演示文件 — demo data entry in the
    real product; empty state should point to real files.
14. 知识/记忆 empty states have no next step button
    （连接后端/添加知识）; 例行 does it right （上面创建一个）.
15. 例行/提醒 exists twice: work 例行 tab and settings 员工
    提醒与例行 with its own create forms. One authority, one entry.

### Org
16. Hughes card + chain pills + left roster chain = same
    reporting chain shown three times on one screen.
17. 组织管理/空间办公室管理 are huge empty fold cards;
    3D 办公室总览 floats detached at bottom-right corner,
    unrelated to the folds above it.

### Connect model
18. Supplier preset defaults to OpenAI while Hughes's route is
    DeepSeek (tentative); first screen should not presume OpenAI.
19. Subscription section shows ChatGPT/Claude/Gemini although
    subscription Client IDs are ruled not-now; three dead
    brand names before the working API-Key path is done.
20. Page is long fold stack （高级/订阅/目录/绑定/厂商/本地）;
    simple path (pick, paste, connect) is good but buried
    above six advanced folds with repeated 未连接后端 copy.

### Apps / tools / skills
21. Bottom 应用 popup tabs 连接应用/聊天工具/技能， but
    聊天工具 and 技能 land on the identical 工具 page whose
    own tabs read 连接应用/技能/聊天工具/外部工具接口.
    Two names, one page, tab order differs. Dedup to one set.
22. Built-in tool cards （浏览器/电脑/文件/插件/MCP/终端） show
    toggles ON + 已启用 while backend is unconnected — claims
    enabled state that cannot be true yet.
23. Connect-apps catalogue is a huge brand wall, every card
    with a 连接 button, no search-first or recommended-first
    ordering for a one-person owner; unconnected state not
    stated at top like other pages.

### Settings
24. Theme row description 浅色为默认形态，深色为可选外观 does
    not mention the approved 跟随系统 option now in selector.
25. 通知提醒 row buttons are 搜索 and 通知中心 — neither is a
    notification setting; misplaced entries.
26. Advanced fold categories overlap: 例行与提醒 / 日常操作 /
    系统类 / 高级操作 / 连接与数据 repeat the same topics
    （提醒/例行/备份/连接/白名单 appear in several). One topic,
    one place (safety copy excepted).
27. 用量 budget soft reminder $20/month sits next to approved
    spend defaults $5/employee/day + $1/task shown nowhere;
    two budget languages, neither explained against the other.
28. Create-Bot identity selector (Hughes screenshot): two big
    capsules 空间负责人/成员 look like mode switch, selected
    state weak, reporting line text does not follow selection.
    Plus seven findings in create-bot audit (duplicate default
    avatar, group names overpromise, collab default fits
    neither case, no lead/member differentiation, model
    selector single option no hint, CEO chain generic,
    随机名字 can erase 贾维斯）.

### Mobile
29. Mobile menu 工作 returns to the empty home with no work
    tabs; 任务/例行/记忆/知识/文件 reachable only via 日历.
    Desktop/mobile entry logic differs.
30. Mobile top bar crowds five controls （设置 icon + 连接后端 +
    全部空间 + 搜索 + ＋） and 设置 duplicates menu 设置.
31. Mobile home order: welcome text, then mascot, then roster
    empty state — mascot placement and huge empty middle make
    first screen feel unfinished vs desktop.

### Cross-cutting
32. 未连接后端 repeated on nearly every card/page (honest but
    noisy): one global state + per-card only where it changes
    what the owner can do.
33. Duplicate entries for one action: 创建第一位员工 x4 places,
    连接模型 x3, 通知 x3 (bottom/settings/search). Keep the
    primary, remove or demote echoes.
34. Empty states inconsistent: some give next step （例行）,
    some dead-end （知识/通知/记忆）. One empty-state pattern:
    what is empty + one next-step button.

## Verdict

Skeleton is reasonable: three zones, five menu entries, safe
defaults, honest unconnected/unbuilt labelling, simple create
path. Unreasonable parts cluster in three causes: registry/
capability dumping under owner pages (11-13), duplicate
entries and synonyms (8,15,21,26,33), and dead-looking or
over-claiming controls (2,4,22,28). Fix in UI-owner batches
with horizontal comparison; no shape change needed.
Unverified: connected-backend states, with-employee chat/task
flows, English locale, Windows/real GPU, CI terminal.
