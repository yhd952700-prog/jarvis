# Connected-backend / with-employee / English audit — 2026-12-26

Hughes: the connected state, with-employee chat/tasks, and the English
UI must also be looked at, not only the empty unconnected shell.
Read-only true-click audit. Isolated gateway (own port 19131, own
data dir, mock model, no Hughes data/Key) at integration
0ba846f66, workbench served same-origin `?live=1&api=`, desktop
1280x900 + mobile 390x844, headless Chromium, pageerror 0 both
ends, overflow 0 both ends. Evidence: programme workspace
`connected-audit-20261226/` (shots*/ + flow*.json + gateway.log).
Host load was 15-18 throughout; timings below are confounded by
that and are labelled as such. No UI/backend code changed; fixes
belong to the workbench-ui owner / backend lines, shape unchanged.

## What was actually walked

1. Connected empty roster -> create CEO (two-step draft confirm,
   POST creation-drafts 201 + confirm 201) -> roster shows CEO.
2. Create second employee (member default) -> roster CEO + member,
   member chat opens, message sent (POST /v1/chat/stream 200),
   honest no-model reply with resend entry.
3. Dispatch form （派给谁/任务内容/派出）, right-zone keys
   暂停/停止/接管/成果/日志/刷新， notifications popup, org page,
   settings, language switch to English, English home/menu/
   settings/work/chat, mobile home + member chat.

## Reasonable (keep)

1. Connected counters （待审批/失败/在跑/昨夜完成/未读） replace the
   unconnected banner; no-model banner is one line with a direct
   去连接模型 entry.
2. Creation draft confirm states 取消会丢弃草稿，不留半成品；
   created employee lands in its own chat; roster identity labels
   CEO/成员 plain.
3. Chat with no model: honest 还没有连接模型…请到连接模型…重新
   发送， with 重发上一条， no fake reply. Suggestion chips
   （汇报/计划/待批准/全部任务） match owner jobs.
4. Right zone with an employee: current employee / permission
   （安全默认（继承全局）（已授 0/47）) / approval lines carry real
   backend values; 日志 opens with honest 暂无任务可回放日志；
   刷新 works.
5. English UI is real: home/menu/settings/work/chat render in
   English (Skip to main content, Pending approval, Assign task,
   Settings/General/Employees/Permissions/Vault/Usage), employee
   names and prior Chinese chat content stay as-is, which is right.
6. Mobile with employees: roster loads, member chat opens with
   history, counters and dispatch entry present.
7. Timeout honesty: when the backend stalls the UI says
   未连接真实后端：请求后端超时…不显示假数据 with 重试连接，
   never invents a roster.

## Unreasonable / defects (fix list)

### Connected flows
1. **Dispatch is broken connected**: 派出 posts
   `POST /v1/goals/assign` and gets **404**; no task is created,
   the right zone then shows 任务读取失败：请求后端超时. The
   route exists (`src/gateway/ai_management.py` assign_goal,
   404 = named employee not found in that registry), so a
   workbench-created employee is not dispatchable through the
   unified DispatchForm. This is the core loop; fix first.
   FIXED 2026-12-26: see `docs/ASSIGN-FIX-20261226.md`.
2. **Create-before-roster-loaded race**: opening create while the
   roster is still loading shows the first-employee CEO form
   （创建第一位员工/第一位是 CEO） even though a CEO already
   exists in the backend, and accepts a draft under that form.
   Identity must wait for roster truth or re-check on open.
3. **Created-employee modal blocks everything**: after creation a
   已创建员工 modal with 完成 sits over chat/dispatch; every
   underlying control is unreachable until dismissed, and the
   toast 已创建员工…已进入它的独立聊天 repeats the same fact.
   One surface, auto-dismiss or inline.
4. **Gateway wedge under load**: event loop stalled 15s -> 269s,
   /v1/health unanswered >2min, mobile roster timed out at 15s
   showing 还没有员工 while two employees exist. Host load 15-18
   confounds severity, but health must not die with the loop;
   re-measure at load <4 before sizing the fix.
5. Failing background calls on connected pages:
   `GET /v1/ready/subsystems` 503, `GET /v1/federation/status`
   404, `GET /v1/rss/*` 404 (x3), `GET /v1/enterprise/mail/status`
   422. Either wire them or stop calling; silent 404 polling is
   registry noise in the owner's console.
6. Permission/approval lines sit at 同步中… for a long time on
   every employee switch before real values land; show last
   known or a plain loading state with reason.
7. 成果 card says 后端未返回成果正文 above 还没有成果 — backend
   wording for the owner; plain words （还没有成果） suffice.
8. Chat send button and several icon buttons have no aria-label
   (empty text + empty aria in DOM dump); keyboard/screen-reader
   users cannot name them. Same class as button inventory rule.
9. Member status flips 离线 -> 思考 -> 待命 while CEO shows 待命；
   离线 for a just-created member with no model reads as broken,
   not idle. One status vocabulary.
10. Org page still carries React Flow / 组织管理（空间/节点/模板/
    群聊） registry wording under the plain reporting chain.

### English UI
11. Language row in settings （简体中文） does not open options on
    click in the connected build; English was only reachable by
    setting `jarvis-lang=en` storage + reload. The owner-facing
    switch must work by clicking. (Verify: row may need the
    select affordance the theme row has.)
12. English residue: 62 CJK chars on English home, 47 on English
    settings — prior Chinese chat content and employee name are
    correct to keep, but chrome residue remains （成员 role label
    in roster/chat header, permission line 安全默认（继承全局）
    untranslated, 审计成员 · 成员）. Role/permission chrome must
    translate; user content must not.
13. English settings date-format description says "shown in this
    timezone" (copy drift from the timezone row).

### Mobile connected
14. Mobile first load under load timed out and presented
    还没有员工 + 创建第一位员工 as the main action while the
    backend already had CEO + member — same race as item 2, worse
    on mobile: never offer first-CEO creation before roster truth.
15. Mobile chat header packs status + full permission + approval
    sentences into one long line; truncate to status, details
    behind 员工资料.

## Unverified

Real model connected (DeepSeek tentative, Hughes connects),
approval flow with a pending approval, task running to
deliverable (blocked by item 1), Space with employees assigned,
Windows/real GPU, CI terminal. English verified via storage
switch because the settings row did not open (item 11).
