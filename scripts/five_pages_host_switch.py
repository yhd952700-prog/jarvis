#!/usr/bin/env python3
"""Five-pages host-switch readiness check (Hughes 2026-12-30 batch10).

Comparison prep only: the 定版 workbench is untouched and the host
page switch waits for Hughes's nod. This reports, from real source,
which of the five island mounts the host (ui2-clean/index.html)
actually calls today versus exported-but-uncalled in entry.ts.
Batch11: exported in source is not shipped -- a mount also has to
be present in the host bundle and the secondary-islands chunk, or
the host has nothing to call. Today only apps is in both bundles;
the other four exist only in entry.ts source, so the nod switch
must rebuild the islands bundle before wiring host calls.
Batch12: the full source chain (island definition -> secondary
chunk re-export -> loader proxy -> entry export) is already
complete for all five, so the bundle is merely stale, not missing
source. Rebuild is npm --prefix frontend run build:secondary
(secondary chunk) plus build:islands (host boot injection);
--require-all also demands the source chain, so a bundle built
from broken source cannot fake green.
Batch13: frontend chain alone still clicks 404 if the island's
backend route is missing, so each page also checks its gateway
route exists in source (memory composes prefix + /entries).
Route in source is not a switched backend; Hughes still cannot
click real data until cutover, labelled owed.
Batch14: a defined router that gateway main.py never
include_router-registers still serves 404, so each page also
checks its import + include_router registration in main.py.
Registered in source is still not a switched backend.
Batch15: a mounted router still 404/405s if the island calls the
wrong path or method, so each page also pairs its actual frontend
call sites (apps via the host bridge request(), the other four via
island api()) with real backend method+path endpoint decorators.
Call contract in source is still not a switched backend.
Batch16: a right path/method still 401s without auth -- the
gateway only accepts a Bearer header (policy
require_bearer_payload, X-Jarvis-Token/Authorization, no
cookie). Apps rides the host bridge, which attaches
Authorization from its closure token; the other four islands'
api() sends only same-origin credentials and cannot reach that
closure, so today auth_header is honestly False for the four
and the nod switch must wire the host token (or bridge
request) into the islands before they can click real data.
Batch17: an authenticated 200 still renders empty if the
island parses field names the backend does not return, so each
page also pairs the frontend data.<field> reads (apps
needs_attention via the host) with the exact backend return
keys. Shape in source is still not a switched backend.
Batch18: a readable response is not an accepted request -- a
mounted, authenticated route still 422s if the island's
POST/PATCH body field names miss the backend request model, so
each page also pairs its actual body fields (skills
entrypoint/params/mode, tools text/options, channels
sender_id, memory text/source, apps api_key/redirect_uri/
disabled via the host) with the backend model fields. Request
shape in source is still not a switched backend.
Batch19: right fields still miss the route if a dynamic path
segment needs escaping and is spliced raw -- apps/skills/tools
encodeURIComponent their ids, but channels splices ch.name and
memory splices en.id unencoded, so a name/id carrying a slash,
space or # 404s (or hits the wrong route) after the nod switch;
path_encoding is honestly False for those two until the nod
wiring encodes them. Encoding in source is still not a switched
backend.
Batch20: an encoded, authenticated call can still fail, and a
failure Hughes cannot read is a dead end -- backend errors carry
detail (a string, or {code, message} via HTTPException/deny), the
apps host parseError and the skills/tools/channels api() surface
body.detail, but memory api() throws only "HTTP <status>" and
never reads the body, so memory failures would show a bare code
with no reason after the nod switch; error_detail is honestly
False for memory until the nod wiring parses detail there too.
Detail parsing in source is still not a switched backend.
Batch21: a readable failure is still not a safe click -- a write
button that stays live during its POST double-fires on a double
click. Apps guards with busyRef + disabled={busy}, skills with a
busy key, tools with busy; channels and memory act() has no busy
guard at all, so memory add duplicates the entry and channels
enable/whitelist POST twice and race the reload after the nod
switch; double_submit_guard is honestly False for those two until
the nod wiring disables their write buttons in flight. A busy
guard in source is still not a switched backend.
Batch22: a guarded click is still not a bounded wait -- apps
rides the host bridge whose request() defaults rawFetch to a
15000ms AbortController timeout, but the other four islands'
api() fetch carries no signal and no timeout, so a hung backend
leaves their loading skeleton spinning forever, no error and no
retry, after the nod switch; request_timeout is honestly False
for those four until the nod wiring gives api() an abort
timeout. A timeout in source is still not a switched backend.
Batch23: a bounded wait is still not an honest offline state --
the four islands' load() decides offline vs error by checking
String(e).includes("404"/"401"), but skills/tools/channels
api() replaces "HTTP <status>" with body.detail.message before
throwing, so the status never reaches that check and a 401
(exactly what the missing auth header causes after the nod)
renders as a generic error instead of the offline state;
offline_detection is honestly False for those three until the
nod wiring preserves the status (e.g. on the error object).
Memory keeps the bare status, so its detection works -- at the
cost of batch20's missing detail; apps receives live/err from
the host snapshot. Detection in source is still not a switched
backend.
Batch24: an honest offline state is still not a findable list --
apps, tools and memory carry a type="search" box, but skills
(the longest catalogue of the five) and channels render their
whole list with no search input at all, so after the nod switch
Hughes must scroll the full skills list to find one skill;
search_entry is honestly False for those two until the nod
wiring adds a search box there. A search box in source is still
not a switched backend.
Batch25: a findable list is still not a complete list -- memory
loads entries?limit=100 and never reads the backend has_more
flag, so entries past the first 100 are silently invisible: no
total, no load-more, no truncation notice, and Hughes would
think Jarvis forgot them. Apps shows totalApps with view-all,
skills/tools show the backend total, channels loads its full
list with no limit parameter; truncation_notice is honestly
False for memory until the nod wiring surfaces has_more (total
or load-more). A notice in source is still not a switched
backend.
Batch26: a complete list is still not a safe misclick -- the
highest-risk write on each page needs an explicit confirm step.
Apps revoke sits behind a confirm modal, memory delete is
two-step, tools has no destructive write at all; but skills
approve-always grants standing execution permission on one
click beside approve-once, and channels whitelist-remove kicks
a sender out on one click, neither with a confirm step, so
destructive_confirm is honestly False for those two until the
nod wiring adds a confirm there. A confirm in source is still
not a switched backend.
Batch27: a confirmed write is still not a known result -- after
a successful write Hughes must see it landed, not guess from a
silently reloaded list. Apps shows authResult in role="status",
skills show a per-run notice in role="status", tools show the
run result in role="status"; but channels and memory writes
(enable/disable, whitelist add/remove, memory add/edit/delete)
only reload the list with no success status at all, so
success_feedback is honestly False for those two until the nod
wiring adds a landed signal there. Feedback in source is still
not a switched backend.
Batch28: a known result is still not fresh data -- in the
ready state only memory can re-fetch (its search button reloads
the current query); apps onRetry lives only on the error page
and skills/tools/channels load() runs only on mount and
offline/error retry, so channel status, skill approvals, the
tool catalogue and connection state freeze at open time with
no refresh entry, and ready_refresh is honestly False for
those four until the nod wiring adds a ready-state refresh.
A refresh in source is still not a switched
backend.
Batch29: fresh data is still not an honest empty state -- an
empty list must say why it is empty. Apps splits search miss /
none connected / none attention / empty category, and skills
and channels carry no search or filter so their empty state
can only mean an empty catalogue; but tools renders "no
matching tool, try another word" even when the catalogue
itself is empty and no query was typed, and memory renders
"nothing remembered yet" even when a search simply missed,
so Hughes cannot tell "Jarvis forgot" from "search found
nothing" after the nod switch; empty_context is honestly
False for those two until the nod wiring splits the empty
state by cause. A split in source is still not a switched
backend.
Batch30: an honest empty state is still not the latest data --
the four islands' load() carries no sequence guard, so a slow
earlier response can overwrite a newer one: memory search A
then B with A landing last shows A's results under B's query,
and a pre-write reload landing after the post-write reload
resurrects the old list. Apps is prop-driven from the host
snapshot with no island fetch to race, so stale_response_guard
is honestly False for the four until the nod wiring stamps
each load with a sequence and drops stale landings. A guard in
source is still not a switched backend.
--check always reports honestly; --require-all exits non-zero until
every mount is host-called, so nobody can claim the switch landed
before it did. No counts are pinned; call sites are read live.
"""
import argparse
import json
import re
import sys
from pathlib import Path

PAGES = (
    ("apps", "连接应用", "mountAppsIsland", "apps-island.tsx",
     "src/gateway/connect_apps.py", ('"/v1/connect-apps"',),
     ("from .connect_apps import router as connect_apps_router",
      "app.include_router(connect_apps_router")),
    ("skills", "技能", "mountSkillRunIsland", "skill-run-island.tsx",
     "src/gateway/skills.py", ('"/v1/skills"',),
     ("from .skills import router as skills_router",
      "app.include_router(skills_router")),
    ("tools", "工具", "mountToolsRunIsland", "tools-run-island.tsx",
     "src/gateway/text_tools_api.py", ('"/v1/text-tools"',),
     ("from .text_tools_api import router as text_tools_router",
      "app.include_router(text_tools_router")),
    ("channels", "聊天渠道", "mountChannelsIsland",
     "channels-island.tsx", "src/gateway/channels.py",
     ('"/v1/channels"',),
     ("from .channels import build_router as _build_channels_router",
      "app.include_router(_build_channels_router(")),
    ("memory", "记忆·知识", "mountMemoryIsland", "memory-island.tsx",
     "src/gateway/account_memory.py",
     ('prefix="/v1/memory"', '@router.get("/entries")'),
     ("from .account_memory import router as memory_router",
      "app.include_router(memory_router)")),
)


# page -> (frontend file, frontend call needles, backend needles);
# backend file is the page's route_file from PAGES.
CALLS = {
    "apps": ("ui2-clean/index.html",
             ('request("/v1/connect-apps/summary"',
              'request("/v1/connect-apps/activepieces/status"'),
             ('@router.get("/summary")',
              '@router.get("/activepieces/status")')),
    "skills": ("frontend/src/workbench/skill-run-island.tsx",
               ('api("/v1/skills")', '"/run"',
                '+ "/approve"', '+ "/reject"'),
               ('@router.post("/{skill_id}/run")',
                '@router.post("/approvals/{approval_id}/approve")',
                '@router.post("/approvals/{approval_id}/reject")')),
    "tools": ("frontend/src/workbench/tools-run-island.tsx",
              ('api("/v1/text-tools/catalog")', '"/v1/text-tools/run/"'),
              ('@router.get("/catalog")',
               '@router.post("/run/{tool_id}")')),
    "channels": ("frontend/src/workbench/channels-island.tsx",
                 ('api("/v1/channels")', '"/whitelist/remove"',
                  '"/disable"'),
                 ('@router.post("/{name}/whitelist/remove")',
                  '@router.post("/{name}/disable")')),
    "memory": ("frontend/src/workbench/memory-island.tsx",
               ('api("/v1/memory/entries?limit=100&q="',
                'method: "PATCH"', 'method: "DELETE"'),
               ('@router.get("/entries")',
                '@router.patch("/entries/{entry_id}")',
                '@router.delete("/entries/{entry_id}")')),
}


# page -> (frontend file, frontend data-field needles, backend
# return-key needles); backend file is the page route_file.
SHAPES = {
    "apps": ("ui2-clean/index.html", ("needs_attention",),
             ('"needs_attention":',)),
    "skills": ("frontend/src/workbench/skill-run-island.tsx",
               ("data.skills", "data.total", "data.state",
                "data.approval"),
               ('"skills":', '"total":', '"state":',
                '"approval": {')),
    "tools": ("frontend/src/workbench/tools-run-island.tsx",
              ("data.tools", "data.api_connected", "data.result"),
              ('"tools":', '"api_connected":', '"result":')),
    "channels": ("frontend/src/workbench/channels-island.tsx",
                 ("data.channels",), ('"channels":',)),
    "memory": ("frontend/src/workbench/memory-island.tsx",
               ("data.entries",), ('"entries":',)),
}


# page -> (frontend file, frontend body-field needles, backend
# request-model field needles); backend file is the route_file.
REQUESTS = {
    "apps": ("ui2-clean/index.html",
             ("body: { api_key: apiKey }",
              "body: { redirect_uri: redirectUri }",
              "body: { disabled: !!disabled }"),
             ("api_key: str", "redirect_uri: str",
              "disabled: bool")),
    "skills": ("frontend/src/workbench/skill-run-island.tsx",
               ("{ entrypoint: ep.id, params: {} }",
                '{ mode: action === "approve-always"'),
               ("entrypoint: str", "params: Dict[str, Any]",
                "mode: str")),
    "tools": ("frontend/src/workbench/tools-run-island.tsx",
              ("{ text, options: opts }",),
              ("text: str = Field", "options: Dict[str, Any]")),
    "channels": ("frontend/src/workbench/channels-island.tsx",
                 ("{ sender_id: (member[ch.name] || \"\").trim() }",
                  "{ sender_id: m }"),
                 ('.get("sender_id")',)),
    "memory": ("frontend/src/workbench/memory-island.tsx",
               ("{ text: editText }",
                '{ text: draft.trim(), source: "记忆页" }'),
               ("class MemoryWriteRequest",
                "class MemoryPatchRequest", "source: str = Field")),
}


# page -> (frontend file, encoded needles, raw-splice needles that
# must be absent); a page is encoded only if every dynamic segment
# it splices goes through encodeURIComponent.
ENCODING = {
    "apps": ("ui2-clean/index.html",
             ('connect-apps/accounts/" + encodeURIComponent(id',),
             ('connect-apps/accounts/" + id',)),
    "skills": ("frontend/src/workbench/skill-run-island.tsx",
               ("encodeURIComponent(skill.id)",
                "encodeURIComponent(approvalId)"),
               ('"/v1/skills/" + skill.id', "+ approvalId +")),
    "tools": ("frontend/src/workbench/tools-run-island.tsx",
              ("encodeURIComponent(picked.id)",),
              ('"/v1/text-tools/run/" + picked.id',)),
    "channels": ("frontend/src/workbench/channels-island.tsx",
                 ("encodeURIComponent(ch.name)",),
                 ('"/v1/channels/" + ch.name',)),
    "memory": ("frontend/src/workbench/memory-island.tsx",
               ("encodeURIComponent(query)",
                "encodeURIComponent(en.id)"),
               ('"/v1/memory/entries/" + en.id',)),
}


# page -> (frontend file, frontend detail-parse needles, backend
# detail-emit needles); backend file is the page route_file. A page
# surfaces the failure reason only if its api()/bridge reads
# body.detail instead of throwing a bare HTTP status.
ERRORS = {
    "apps": ("ui2-clean/index.html",
             ("function parseError", "body.detail"),
             ("detail={",)),
    "skills": ("frontend/src/workbench/skill-run-island.tsx",
               ("body?.detail?.message",), ("detail=",)),
    "tools": ("frontend/src/workbench/tools-run-island.tsx",
              ("body?.detail?.message",), ("detail=",)),
    "channels": ("frontend/src/workbench/channels-island.tsx",
                 ("body?.detail?.message",), ("detail={",)),
    "memory": ("frontend/src/workbench/memory-island.tsx",
               ("body?.detail?.message",), ("raise deny(",)),
}


# page -> (frontend file, busy-guard needles); a page is guarded
# only if its write buttons disable while a POST is in flight.
BUSY = {
    "apps": ("frontend/src/workbench/apps-island.tsx",
             ("if (busyRef.current) return;", "disabled={busy}")),
    "skills": ("frontend/src/workbench/skill-run-island.tsx",
               ("const [busy, setBusy]", "disabled={busy === key}")),
    "tools": ("frontend/src/workbench/tools-run-island.tsx",
              ("const [busy, setBusy] = useState(false);",
               "disabled={busy}")),
    "channels": ("frontend/src/workbench/channels-island.tsx",
                 ("const [busy, setBusy]", "disabled={busy}")),
    "memory": ("frontend/src/workbench/memory-island.tsx",
               ("const [busy, setBusy]", "disabled={busy}")),
}


# page -> (frontend file, timeout needles); a page is bounded
# only if its fetch aborts instead of hanging forever. Apps goes
# through the host bridge request() default 15000ms rawFetch
# timeout; the other four must carry their own AbortController.
TIMEOUT = {
    "apps": ("ui2-clean/index.html",
             ("rawFetch(path, o, o.timeoutMs || 15000)",
              "ctl.abort()")),
    "skills": ("frontend/src/workbench/skill-run-island.tsx",
               ("AbortController", "signal:")),
    "tools": ("frontend/src/workbench/tools-run-island.tsx",
              ("AbortController", "signal:")),
    "channels": ("frontend/src/workbench/channels-island.tsx",
                 ("AbortController", "signal:")),
    "memory": ("frontend/src/workbench/memory-island.tsx",
               ("AbortController", "signal:")),
}


# page -> (frontend file, needles); a page detects offline only
# if the HTTP status survives api()'s throw into load()'s
# includes("404"/"401") check (apps: host live/err snapshot).
OFFLINE = {
    "apps": ("frontend/src/workbench/apps-island.tsx",
             ("未连接后端", "snap.err")),
    "skills": ("frontend/src/workbench/skill-run-island.tsx",
               ('includes("401")', "err.status = res.status")),
    "tools": ("frontend/src/workbench/tools-run-island.tsx",
              ('includes("401")', "err.status = res.status")),
    "channels": ("frontend/src/workbench/channels-island.tsx",
                 ('includes("401")', "err.status = res.status")),
    "memory": ("frontend/src/workbench/memory-island.tsx",
               ('throw new Error("HTTP " + res.status)',
                'includes("401")')),
}


# page -> (frontend file, search-box needles); a page is findable
# only if its list carries a real search input, not just rows.
SEARCH = {
    "apps": ("frontend/src/workbench/apps-island.tsx",
             ('type="search"', 'placeholder="在应用中搜索"')),
    "skills": ("frontend/src/workbench/skill-run-island.tsx",
               ('type="search"',)),
    "tools": ("frontend/src/workbench/tools-run-island.tsx",
              ('type="search"', 'placeholder="名字 / 编号 / 库"')),
    "channels": ("frontend/src/workbench/channels-island.tsx",
                 ('type="search"',)),
    "memory": ("frontend/src/workbench/memory-island.tsx",
               ('type="search"', 'aria-label="搜索记忆"')),
}


# page -> (frontend file, completeness needles); a page is
# honest about truncation only if it shows the backend total /
# view-all, loads the full list with no limit, or surfaces the
# backend has_more flag instead of silently capping the list.
TRUNCATION = {
    "apps": ("frontend/src/workbench/apps-island.tsx",
             ("snap.totalApps", "查看全部应用")),
    "skills": ("frontend/src/workbench/skill-run-island.tsx",
               ("后端共 {total} 个技能",)),
    "tools": ("frontend/src/workbench/tools-run-island.tsx",
              ("后端共 {total} 个工具",)),
    "channels": ("frontend/src/workbench/channels-island.tsx",
                 ('api("/v1/channels")', "channels.map")),
    "memory": ("frontend/src/workbench/memory-island.tsx",
               ("data.has_more",)),
}


# page -> (frontend file, confirm-step needles, destructive
# needles); a page is guarded only if its highest-risk write
# sits behind an explicit confirm step, or the page has no
# destructive write at all (tools).
CONFIRM = {
    "apps": ("frontend/src/workbench/apps-island.tsx",
             ("确认撤销",), ("撤销连接",)),
    "skills": ("frontend/src/workbench/skill-run-island.tsx",
               ("确认记住授权",), ('"approve-always"',)),
    "tools": ("frontend/src/workbench/tools-run-island.tsx",
              (), ("DELETE", "/remove", "撤销")),
    "channels": ("frontend/src/workbench/channels-island.tsx",
                 ("确认移出",), ("/whitelist/remove",)),
    "memory": ("frontend/src/workbench/memory-island.tsx",
               ("确认删掉",), ('method: "DELETE"',)),
}


# page -> (frontend file, success-feedback needles); a page
# shows a landed result only if a successful write surfaces a
# role="status" signal instead of silently reloading the list.
FEEDBACK = {
    "apps": ("frontend/src/workbench/apps-island.tsx",
             ('role="status"', "{authResult}")),
    "skills": ("frontend/src/workbench/skill-run-island.tsx",
               ('role="status"', "{notice[key]}")),
    "tools": ("frontend/src/workbench/tools-run-island.tsx",
              ('role="status"', "jc-tools-run-result")),
    "channels": ("frontend/src/workbench/channels-island.tsx",
                 ('role="status"',)),
    "memory": ("frontend/src/workbench/memory-island.tsx",
               ('role="status"',)),
}


# page -> (frontend file, ready-refresh needles); a page can
# re-fetch in the ready state only if a ready-state control
# reloads it (memory search reloads the current query); retry
# on the offline/error page does not count.
REFRESH = {
    "apps": ("frontend/src/workbench/apps-island.tsx",
             (">刷新<", "bridge.onRetry()")),
    "skills": ("frontend/src/workbench/skill-run-island.tsx",
               (">刷新<", "onClick={load}")),
    "tools": ("frontend/src/workbench/tools-run-island.tsx",
              (">刷新<", "onClick={load}")),
    "channels": ("frontend/src/workbench/channels-island.tsx",
                 (">刷新<", "onClick={load}")),
    "memory": ("frontend/src/workbench/memory-island.tsx",
               ("onClick={() => load(q)}",)),
}


# page -> (frontend file, empty-cause needles); a page splits
# its empty state by cause only if search-miss and empty
# catalogue read differently, or the page has no search/filter
# so empty can only mean an empty catalogue (skills/channels).
EMPTY = {
    "apps": ("frontend/src/workbench/apps-island.tsx",
             ('title={q ? "没找到这个应用"',
              '"还没有已连接的应用"', '"没有需要处理的应用"')),
    "skills": ("frontend/src/workbench/skill-run-island.tsx",
               ('title="还没有可运行的技能"',)),
    "tools": ("frontend/src/workbench/tools-run-island.tsx",
              ('title={query ? "没有匹配的工具"',
               '"还没有可运行的工具"')),
    "channels": ("frontend/src/workbench/channels-island.tsx",
                 ('title="还没有渠道"',)),
    "memory": ("frontend/src/workbench/memory-island.tsx",
               ('title={q ? "没找到这条记忆"',
                '"还没有记住的事"')),
}


# page -> (frontend file, stale-guard needles); a page drops
# stale landings only if each load is sequence-stamped and a
# late earlier response is discarded (apps: prop-driven host
# snapshot, no island fetch to race).
STALE = {
    "apps": ("frontend/src/workbench/apps-island.tsx",
             ("{ snap: AppsSnapshot; bridge: AppsBridge }",)),
    "skills": ("frontend/src/workbench/skill-run-island.tsx",
               ("loadSeq.current",)),
    "tools": ("frontend/src/workbench/tools-run-island.tsx",
              ("loadSeq.current",)),
    "channels": ("frontend/src/workbench/channels-island.tsx",
                 ("loadSeq.current",)),
    "memory": ("frontend/src/workbench/memory-island.tsx",
               ("loadSeq.current",)),
}


def _stale_match(root, page):
    front_file, needles = STALE[page]
    front = (root / front_file).read_text(encoding="utf-8")
    return all(n in front for n in needles)


def _empty_match(root, page):
    front_file, needles = EMPTY[page]
    front = (root / front_file).read_text(encoding="utf-8")
    return all(n in front for n in needles)


def _refresh_match(root, page):
    front_file, needles = REFRESH[page]
    front = (root / front_file).read_text(encoding="utf-8")
    return all(n in front for n in needles)


def _feedback_match(root, page):
    front_file, needles = FEEDBACK[page]
    front = (root / front_file).read_text(encoding="utf-8")
    return all(n in front for n in needles)


def _confirm_match(root, page):
    front_file, confirm, destructive = CONFIRM[page]
    front = (root / front_file).read_text(encoding="utf-8")
    if not any(n in front for n in destructive):
        return True
    return bool(confirm) and all(n in front for n in confirm)


def _truncation_match(root, page):
    front_file, needles = TRUNCATION[page]
    front = (root / front_file).read_text(encoding="utf-8")
    return all(n in front for n in needles)


def _search_match(root, page):
    front_file, needles = SEARCH[page]
    front = (root / front_file).read_text(encoding="utf-8")
    return all(n in front for n in needles)


def _offline_match(root, page):
    front_file, needles = OFFLINE[page]
    front = (root / front_file).read_text(encoding="utf-8")
    return all(n in front for n in needles)


def _timeout_match(root, page):
    front_file, needles = TIMEOUT[page]
    front = (root / front_file).read_text(encoding="utf-8")
    return all(n in front for n in needles)


def _busy_match(root, page):
    front_file, needles = BUSY[page]
    front = (root / front_file).read_text(encoding="utf-8")
    return all(n in front for n in needles)


def _error_match(root, page, route_file):
    front_file, front_needles, back_needles = ERRORS[page]
    front = (root / front_file).read_text(encoding="utf-8")
    back = (root / route_file).read_text(encoding="utf-8")
    return (all(n in front for n in front_needles)
            and all(n in back for n in back_needles))


def _encoding_match(root, page):
    front_file, encoded, raw = ENCODING[page]
    front = (root / front_file).read_text(encoding="utf-8")
    return (all(n in front for n in encoded)
            and not any(n in front for n in raw))


def _request_match(root, page, route_file):
    front_file, front_needles, back_needles = REQUESTS[page]
    front = (root / front_file).read_text(encoding="utf-8")
    back = (root / route_file).read_text(encoding="utf-8")
    return (all(n in front for n in front_needles)
            and all(n in back for n in back_needles))


def _shape_match(root, page, route_file):
    front_file, front_needles, back_needles = SHAPES[page]
    front = (root / front_file).read_text(encoding="utf-8")
    back = (root / route_file).read_text(encoding="utf-8")
    return (all(n in front for n in front_needles)
            and all(n in back for n in back_needles))


def _calls_match(root, page, route_file):
    front_file, front_needles, back_needles = CALLS[page]
    front = (root / front_file).read_text(encoding="utf-8")
    back = (root / route_file).read_text(encoding="utf-8")
    return (all(n in front for n in front_needles)
            and all(n in back for n in back_needles))


def scan(root):
    root = Path(root)
    host = (root / "ui2-clean/index.html").read_text(encoding="utf-8")
    entry = (root / "frontend/src/workbench/entry.ts").read_text(
        encoding="utf-8")
    secondary_path = root / "ui2-clean/assets/secondary-islands.js"
    secondary = (secondary_path.read_text(encoding="utf-8")
                 if secondary_path.exists() else "")
    wb = root / "frontend/src/workbench"
    loader = (wb / "secondary-loader.ts").read_text(encoding="utf-8")
    chunk = (wb / "secondary-chunk.tsx").read_text(encoding="utf-8")
    gateway_main = (root / "src/gateway/main.py").read_text(
        encoding="utf-8")
    rows = []
    for page, title, mount, island, route_file, needles, reg in PAGES:
        island_src = (wb / island).read_text(encoding="utf-8")
        defined = (f"export function {mount}" in island_src
                   or f"export const {mount}" in island_src)
        proxy = f'proxyMount("{mount}")' in loader
        word = re.compile(r"\b" + re.escape(mount) + r"\b")
        chunk_export = bool(word.search(chunk))
        exported = bool(word.search(entry))
        rows.append({
            "page": page,
            "title": title,
            "mount": mount,
            "exported": exported,
            "island_defined": defined,
            "chunk_export": chunk_export,
            "loader_proxy": proxy,
            "source_chain_ready": bool(
                defined and chunk_export and proxy and exported),
            "in_host_bundle": bool(word.search(host)),
            "in_secondary_bundle": bool(word.search(secondary)),
            "host_called": ("." + mount + "(") in host,
            "backend_route": all(
                n in (root / route_file).read_text(encoding="utf-8")
                for n in needles),
            "backend_registered": all(n in gateway_main for n in reg),
            "frontend_calls_backend": _calls_match(root, page,
                                                   route_file),
            "response_shape": _shape_match(root, page, route_file),
            "request_shape": _request_match(root, page, route_file),
            "path_encoding": _encoding_match(root, page),
            "error_detail": _error_match(root, page, route_file),
            "double_submit_guard": _busy_match(root, page),
            "request_timeout": _timeout_match(root, page),
            "offline_detection": _offline_match(root, page),
            "search_entry": _search_match(root, page),
            "truncation_notice": _truncation_match(root, page),
            "destructive_confirm": _confirm_match(root, page),
            "success_feedback": _feedback_match(root, page),
            "ready_refresh": _refresh_match(root, page),
            "empty_context": _empty_match(root, page),
            "stale_response_guard": _stale_match(root, page),
            "auth_header": (
                'headers["Authorization"] = "Bearer " + token' in host
                if page == "apps" else
                ("Authorization" in island_src
                 or "X-Jarvis-Token" in island_src)),
        })
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true",
                    help="report host call sites (honest, exit 0)")
    ap.add_argument("--require-all", action="store_true",
                    help="exit non-zero unless all five are host-called")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--root", default=str(
        Path(__file__).resolve().parents[1]))
    args = ap.parse_args(argv)
    rows = scan(args.root)
    if args.json:
        print(json.dumps(rows, ensure_ascii=False))
    else:
        for r in rows:
            state = "宿主已调" if r["host_called"] else "等点头未调"
            bundle = ("在宿主 bundle" if r["in_host_bundle"]
                      and r["in_secondary_bundle"]
                      else "不在宿主 bundle")
            chain = "源码链齐" if r["source_chain_ready"] else "源码链缺"
            route = "后端路由齐" if r["backend_route"] else "后端路由缺"
            reg = "后端已注册" if r["backend_registered"] else "后端未注册"
            calls = ("调用契约齐" if r["frontend_calls_backend"]
                     else "调用契约缺")
            auth = "鉴权头齐" if r["auth_header"] else "鉴权头缺"
            shape = ("响应形状齐" if r["response_shape"]
                     else "响应形状缺")
            req = ("请求形状齐" if r["request_shape"]
                   else "请求形状缺")
            enc = ("路径编码齐" if r["path_encoding"]
                   else "路径编码缺")
            err = ("错误原因齐" if r["error_detail"]
                   else "错误原因缺")
            busy = ("防重复点击齐" if r["double_submit_guard"]
                    else "防重复点击缺")
            tout = ("请求超时齐" if r["request_timeout"]
                    else "请求超时缺")
            off = ("未连接判定齐" if r["offline_detection"]
                   else "未连接判定缺")
            srch = ("搜索入口齐" if r["search_entry"]
                    else "搜索入口缺")
            trunc = ("截断明示齐" if r["truncation_notice"]
                     else "截断明示缺")
            conf = ("高风险确认齐" if r["destructive_confirm"]
                    else "高风险确认缺")
            feed = ("成功反馈齐" if r["success_feedback"]
                    else "成功反馈缺")
            fresh = ("就绪刷新齐" if r["ready_refresh"]
                     else "就绪刷新缺")
            empty = ("空态分因齐" if r["empty_context"]
                     else "空态分因缺")
            stale = ("旧响应不盖新齐" if r["stale_response_guard"]
                     else "旧响应不盖新缺")
            print(f"{r['title']} {r['mount']} exported="
                  f"{r['exported']} {chain} {route} {reg} {calls} {auth} "
                  f"{shape} {req} {enc} {err} {busy} {tout} {off} "
                  f"{srch} {trunc} {conf} {feed} {fresh} {empty} "
                  f"{stale} "
                  f"{bundle} {state}")
    if args.require_all:
        missing = [r["mount"] for r in rows
                   if not r["source_chain_ready"]
                   or not r["backend_route"]
                   or not r["backend_registered"]
                   or not r["frontend_calls_backend"]
                   or not r["auth_header"]
                   or not r["response_shape"]
                   or not r["request_shape"]
                   or not r["path_encoding"]
                   or not r["error_detail"]
                   or not r["double_submit_guard"]
                   or not r["request_timeout"]
                   or not r["offline_detection"]
                   or not r["search_entry"]
                   or not r["truncation_notice"]
                   or not r["destructive_confirm"]
                   or not r["success_feedback"]
                   or not r["ready_refresh"]
                   or not r["empty_context"]
                   or not r["stale_response_guard"]
                   or not r["host_called"]
                   or not r["in_host_bundle"]
                   or not r["in_secondary_bundle"]]
        if missing:
            print("host switch not landed, uncalled: "
                  + ", ".join(missing), file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
