# Three-Bot chat + right zone audit — 2026-12-26

Hughes asked separately: first Bot CEO chat/right, space-lead
chat/right, member chat/right — reasonable or not each.
Read-only true-click audit, fixed-name workbench md5 6497f606,
desktop 1280x900, headless Chromium, pageerror 0. Flow in one
session: create CEO 贾维斯 -> create lead 阿管 -> create member
小秘; each auto-enters own chat; capture header/toolbar/
suggestions/input/right zone, open 员工资料 and 派任务, switch
back through roster. Evidence programme workspace
`three-bot-chat-20261226/` (probe.json + 17 screenshots).
No UI code changed. Builds on BOT-CHAT-RIGHT-AUDIT (CEO-only,
15 items) and CREATE-BOT-ADVANCED-AUDIT (7 items); items below
are the three-role comparison, not a re-list of those.

## Reasonable (keep, all three)

1. Create -> auto-enter that Bot's independent chat; roster order
   CEO -> lead -> member; switching roster switches chat, right
   zone title, profile and dispatch target together, no bleed.
2. Reporting chain correct in profile: CEO->Hughes, lead->贾维斯,
   member->阿管. CEO space 全部空间 / 无部门.
3. Dispatch form prefilled per Bot （派给谁 = current Bot) for all
   three; honest 未连接后端时不派出.
4. Right zone per Bot: own workspace isolation line, own computer
   tab, 当前员工/权限/审批， six keys 暂停/停止/接管/成果/日志/刷新，
   honest empty 任务/成果. Same shape = learn once, reasonable.
5. Profile complete and consistent: birthday, duty, status,
   space, department, reporting, model, archive/delete with
   confirm copy.

## Unreasonable — CEO

1. Suggestions identical to lead/member （汇报现在的情况/列今天的
   工作计划/看待批准的事）: CEO is the one who reports to Hughes,
   fine here, but nothing CEO-specific (all-Space overview,
   approvals across Spaces, lead status) in chat or right zone.
2. Right zone is single-Bot view only: no all-Space/lead/member
   roll-up, so CEO chat looks like any member chat with a
   different label. Identity is text-only.
3. 结论证据 card absent in CEO capture but present for lead/member
   below 成果 — same right zone, different cards per role with no
   stated reason (or below-fold inconsistency).

## Unreasonable — space lead

4. Lead created with 空间 未归属空间： a space lead managing no
   Space. Create flow lets lead exist before/without a Space and
   chat/right never prompts to assign/create its Space.
5. Profile shows 部门 未分部门 for lead, although department is
   members-only in create flow — profile contradicts create rule
   (CEO correctly shows 无部门）.
6. Suggestions/right zone not lead-shaped: no member list, no
   dispatch-to-member entry from lead chat (dispatch prefilled to
   lead itself), no Space task roll-up. Lead cannot do lead work
   from its own chat surface.
7. Reporting line in chat header absent: header shows role only,
   向 CEO 汇报 only inside profile.

## Unreasonable — member

8. Suggestions wrong audience: 看待批准的事 / 汇报现在的情况 are
   lead/CEO actions; member gets no duty-shaped starter
   （处理客户询盘… from its own duty) despite duty being known.
9. Member not visually under lead in roster: flat list CEO/lead/
   member same indent/avatar; org relation only in profile text.
   (Create-Bot ruling: members sit below their Space lead.)
10. Member right zone identical authority look: 接管/停止/终端 same
    as CEO/lead, permission line same 安全默认 — no visible
    narrower scope for member, although defaults should differ.
11. 派任务 from member chat prefills member itself; owner
    dispatching to member is right, but member chat offers no
    上报/问负责人 path — escalation is invisible.

## Unreasonable — shared (all three, measured this run)

12. Header double dot all three: `CEO · · 待命`, `空间负责人 · ·
    待命`, `成员 · · 待命` — empty field leaves `· ·`.
13. All three default avatar identical （智者围巾） in roster, chat
    welcome and right computer card — three Bots indistinguishable
    at a glance. (Create audit item 1, now seen x3.)
14. Chat toolbar 会话/搜索消息/导出/共享话题 + welcome entries
    查看全部任务/会话记录/成果文件 duplicate each other, identical
    for all roles, dead-end before first message unconnected.
15. 未连接后端 repeated left banner x2 + terminal + tasks +
    results + evidence; toast 已创建员工 overlaps header each time.
16. Right six keys enabled-looking while unconnected; no per-role
    or per-key reason. 团队电脑 tab same screen all roles.

## Verdict

Skeleton reasonable and consistent: independent chat per Bot,
correct reporting chain, dispatch/profile/right follow current
Bot. Unreasonable core: three roles share one undifferentiated
chat/right surface — identity is a label, not a working
difference. CEO lacks roll-up, lead lacks Space/members, member
lacks duty starters/escalation/narrower scope. Fix in UI-owner
batches, shape unchanged: role-shaped suggestions + right-zone
card per role, lead Space assignment prompt, profile department
rule, roster indent + distinct default avatars, header double dot.
Unverified: connected backend, real model replies, mobile
three-role switching, English locale, Windows/GPU, CI terminal.
