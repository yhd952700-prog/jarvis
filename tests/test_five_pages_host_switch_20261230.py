"""Five-pages host-switch readiness (batch10): comparison prep only.

定版 untouched, host switch waits for Hughes's nod. The check script
reports which island mounts the host actually calls today (apps only)
versus exported-but-uncalled (the other four), so the nod decision is
made on real call sites, not on the comparison page's word. After the
nod, --require-all must pass before anyone claims the switch landed.
"""
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/five_pages_host_switch.py"
PAGE = ROOT / "docs/five-pages-comparison-20261230.html"
DOC = ROOT / "docs/FIVE-PAGES-20261230.md"
MOUNTS = {
    "apps": "mountAppsIsland",
    "skills": "mountSkillRunIsland",
    "tools": "mountToolsRunIsland",
    "channels": "mountChannelsIsland",
    "memory": "mountMemoryIsland",
}


def _mod():
    spec = importlib.util.spec_from_file_location("fp_host_switch", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_scan_reports_real_host_call_sites():
    rows = _mod().scan(ROOT)
    assert [r["page"] for r in rows] == list(MOUNTS)
    by = {r["page"]: r for r in rows}
    for page, mount in MOUNTS.items():
        assert by[page]["mount"] == mount
        assert by[page]["exported"] is True, page
    # today only apps is called by the host; the rest wait for the nod
    assert by["apps"]["host_called"] is True
    for page in ("skills", "tools", "channels", "memory"):
        assert by[page]["host_called"] is False, page
    # batch11: exported in source is not in the shipped bundle.
    # Only apps is in the host bundle + secondary chunk today; the
    # other four mounts exist only in entry.ts source, so the nod
    # switch must rebuild the islands bundle before host calls.
    # batch12: full source chain island->chunk->loader->entry is
    # already complete for all five; only the bundle is stale.
    for page in MOUNTS:
        assert by[page]["island_defined"] is True, page
        assert by[page]["chunk_export"] is True, page
        assert by[page]["loader_proxy"] is True, page
        assert by[page]["source_chain_ready"] is True, page
    # batch13: frontend chain is not enough -- each island's backend
    # route must exist in gateway source or the nod switch clicks 404.
    for page in MOUNTS:
        assert by[page]["backend_route"] is True, page
    # batch14: route defined is not route served -- each router must
    # also be include_router-registered in gateway main.py, or the
    # nod switch still clicks 404 on a defined-but-unmounted router.
    for page in MOUNTS:
        assert by[page]["backend_registered"] is True, page
    # batch15: route registered is not route called right -- each
    # island's actual frontend call paths (apps via host bridge)
    # must pair with real backend method+path endpoints, or the
    # nod switch still clicks 404/405 on a mounted router.
    for page in MOUNTS:
        assert by[page]["frontend_calls_backend"] is True, page
    # batch16: call contract right is not call authenticated --
    # gateway only accepts a Bearer header (policy
    # require_bearer_payload, no cookie), apps rides the host
    # bridge which attaches Authorization, but the other four
    # islands' api() sends only same-origin credentials and the
    # host token lives in a closure they cannot reach, so today
    # the four would click 401 after the nod switch.
    assert by["apps"]["auth_header"] is True
    for page in ("skills", "tools", "channels", "memory"):
        assert by[page]["auth_header"] is False, page
    # batch17: authenticated call is not readable response -- each
    # island parses named fields (data.skills/tools/channels/
    # entries, apps needs_attention) and the backend must return
    # those exact keys, or the nod switch renders an empty page
    # on a 200.
    for page in MOUNTS:
        assert by[page]["response_shape"] is True, page
    # batch18: readable response is not accepted request -- each
    # island's POST/PATCH body fields (skills entrypoint/params/
    # mode, tools text/options, channels sender_id, memory
    # text/source, apps api_key/redirect_uri/disabled) must pair
    # with the backend request-model fields, or the nod switch
    # clicks 422 on a mounted, authenticated route.
    for page in MOUNTS:
        assert by[page]["request_shape"] is True, page
    # batch19: right fields still 404 on a dynamic segment that
    # needs escaping -- skills/tools/apps encodeURIComponent their
    # ids, but channels splices ch.name and memory splices en.id
    # raw into the path, so a name/id with a slash, space or #
    # breaks the route after the nod switch.
    for page in ("apps", "skills", "tools"):
        assert by[page]["path_encoding"] is True, page
    for page in ("channels", "memory"):
        assert by[page]["path_encoding"] is False, page
    # batch20: encoded route is not a readable failure -- backend
    # errors carry detail (string or {code,message}), apps host
    # parseError and skills/tools/channels api() surface it, but
    # memory api() throws only "HTTP <status>", so Hughes would
    # see a bare code with no reason after the nod switch.
    for page in ("apps", "skills", "tools", "channels"):
        assert by[page]["error_detail"] is True, page
    assert by["memory"]["error_detail"] is False
    # batch21: readable failure is not a safe click -- a write
    # button that stays live during its POST double-fires on a
    # double click (memory add duplicates the entry, channels
    # enable/whitelist POST twice and race the reload). Apps
    # busyRef, skills busy key and tools busy disable their
    # buttons in flight; channels/memory act() has no busy
    # guard at all, so their write buttons stay clickable.
    for page in ("apps", "skills", "tools"):
        assert by[page]["double_submit_guard"] is True, page
    for page in ("channels", "memory"):
        assert by[page]["double_submit_guard"] is False, page
    # batch22: guarded click is not a bounded wait -- apps rides
    # the host bridge whose request() defaults rawFetch to a
    # 15000ms AbortController timeout, but the other four islands'
    # api() fetch has no signal/timeout at all, so a hung backend
    # leaves the loading skeleton spinning forever with no error
    # and no retry after the nod switch.
    assert by["apps"]["request_timeout"] is True
    for page in ("skills", "tools", "channels", "memory"):
        assert by[page]["request_timeout"] is False, page
    # batch23: bounded wait is not an honest offline state -- the
    # four islands' load() decides offline vs error by
    # String(e).includes("404"/"401"), but skills/tools/channels
    # api() replaces "HTTP <status>" with body.detail.message, so
    # the status is lost and a 401 (exactly what the missing auth
    # header causes) shows as a generic error, never offline.
    # Memory keeps the bare status so its offline detection works
    # (at the cost of batch20 error_detail); apps gets live/err
    # from the host snapshot.
    for page in ("apps", "memory"):
        assert by[page]["offline_detection"] is True, page
    for page in ("skills", "tools", "channels"):
        assert by[page]["offline_detection"] is False, page
    # batch24: honest offline state is not a findable list -- apps,
    # tools and memory carry a type="search" box, but skills (the
    # longest catalogue of the five) and channels render their
    # whole list with no search input at all, so after the nod
    # switch Hughes must scroll the full skills list to find one.
    for page in ("apps", "tools", "memory"):
        assert by[page]["search_entry"] is True, page
    for page in ("skills", "channels"):
        assert by[page]["search_entry"] is False, page
    # batch25: findable list is not a complete list -- memory
    # loads limit=100 and ignores the backend has_more flag, so
    # entries past 100 are silently invisible (no total, no
    # load-more, no truncation notice). Apps shows totalApps +
    # view-all, skills/tools show backend total, channels loads
    # the full list with no limit parameter.
    for page in ("apps", "skills", "tools", "channels"):
        assert by[page]["truncation_notice"] is True, page
    assert by["memory"]["truncation_notice"] is False
    # batch26: complete list is not a safe misclick -- the
    # highest-risk write on each page needs an explicit confirm
    # step. Apps revoke is a confirm modal, memory delete is
    # two-step, tools has no destructive write at all; but skills
    # "approve-always" (standing grant, one click beside
    # approve-once) and channels whitelist-remove fire on a
    # single click with no confirm after the nod switch.
    for page in ("apps", "tools", "memory"):
        assert by[page]["destructive_confirm"] is True, page
    for page in ("skills", "channels"):
        assert by[page]["destructive_confirm"] is False, page
    # batch27: a confirmed write is still not a known result --
    # after a successful write Hughes must see it landed. Apps
    # shows authResult in role="status", skills show a notice in
    # role="status", tools show the run result in role="status";
    # but channels and memory writes only silently reload the
    # list, no success status at all, so enable/disable,
    # whitelist add/remove and memory add/edit/delete give no
    # landed signal after the nod switch.
    for page in ("apps", "skills", "tools"):
        assert by[page]["success_feedback"] is True, page
    for page in ("channels", "memory"):
        assert by[page]["success_feedback"] is False, page
    # batch28: known result is not fresh data -- in the ready
    # state only memory can re-fetch (its search button reloads
    # the current query); apps onRetry lives only on the error
    # page and skills/tools/channels load() runs only on mount
    # and offline/error retry, so channel status, skill
    # approvals, the tool catalogue and connection state freeze
    # at open time with no refresh entry after the nod switch.
    assert by["memory"]["ready_refresh"] is True
    for page in ("apps", "skills", "tools", "channels"):
        assert by[page]["ready_refresh"] is False, page
    # batch29: fresh data is not an honest empty state -- an
    # empty list must say why it is empty. Apps splits search
    # miss / none connected / none attention / empty category,
    # skills and channels have no search or filter so their
    # empty state can only mean an empty catalogue; but tools
    # shows "no matching tool, try another word" even when the
    # catalogue itself is empty and no query was typed, and
    # memory shows "nothing remembered yet" even when a search
    # simply missed, so Hughes cannot tell "Jarvis forgot"
    # from "search found nothing" after the nod switch.
    for page in ("apps", "skills", "channels"):
        assert by[page]["empty_context"] is True, page
    for page in ("tools", "memory"):
        assert by[page]["empty_context"] is False, page
    # batch30: honest empty state is not the latest data -- the
    # four islands' load() has no sequence guard, so a slow
    # earlier response can overwrite a newer one (memory search
    # A then B: A landing last shows A's results under B's
    # query; a pre-write reload landing after the post-write
    # reload resurrects the old list). Apps is prop-driven from
    # the host snapshot, no island fetch to race.
    assert by["apps"]["stale_response_guard"] is True
    for page in ("skills", "tools", "channels", "memory"):
        assert by[page]["stale_response_guard"] is False, page
    # batch31: the islands bundle was rebuilt and synced into both
    # twin trees, so all five mount names now ship in the host
    # bundle and the secondary chunk. That is bundle presence only:
    # host_called above still shows only apps is actually called,
    # and the auth/timeout/etc. gaps above still block the switch.
    for page in MOUNTS:
        assert by[page]["in_host_bundle"] is True, page
        assert by[page]["in_secondary_bundle"] is True, page


def test_cli_check_and_require_all_fail_closed():
    out = subprocess.run(
        [sys.executable, str(SCRIPT), "--check", "--json",
         "--root", str(ROOT)],
        check=False, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    rows = json.loads(out.stdout)
    assert len(rows) == 5
    strict = subprocess.run(
        [sys.executable, str(SCRIPT), "--require-all",
         "--root", str(ROOT)],
        check=False, capture_output=True, text=True)
    # switch not landed yet: strict mode must fail, never fake green
    assert strict.returncode != 0
    assert "mountMemoryIsland" in strict.stdout + strict.stderr


def test_comparison_page_shows_host_switch_table():
    html = PAGE.read_text(encoding="utf-8")
    for mount in MOUNTS.values():
        assert mount in html, mount
    assert "宿主已调" in html
    assert "等点头未调" in html
    assert "batch11" in html
    assert "batch12" in html
    assert "batch13" in html
    assert "batch14" in html
    assert "batch15" in html
    assert "batch16" in html
    assert "batch17" in html
    assert "batch18" in html
    assert "batch19" in html
    assert "batch20" in html
    assert "batch21" in html
    assert "batch22" in html
    assert "batch23" in html
    assert "batch24" in html
    assert "batch25" in html
    assert "batch26" in html
    assert "batch27" in html
    assert "batch28" in html
    assert "batch29" in html
    assert "batch30" in html
    assert "旧响应不盖新齐" in html
    assert "旧响应不盖新缺" in html
    assert "空态分因齐" in html
    assert "空态分因缺" in html
    assert "就绪刷新齐" in html
    assert "就绪刷新缺" in html
    assert "成功反馈齐" in html
    assert "成功反馈缺" in html
    assert "高风险确认齐" in html
    assert "高风险确认缺" in html
    assert "截断明示齐" in html
    assert "截断明示缺" in html
    assert "搜索入口齐" in html
    assert "搜索入口缺" in html
    assert "未连接判定齐" in html
    assert "未连接判定缺" in html
    assert "请求超时齐" in html
    assert "请求超时缺" in html
    assert "防重复点击齐" in html
    assert "防重复点击缺" in html
    assert "错误原因齐" in html
    assert "错误原因缺" in html
    assert "路径编码齐" in html
    assert "路径编码缺" in html
    assert "请求形状齐" in html
    assert "响应形状齐" in html
    assert "鉴权头缺" in html
    assert "调用契约齐" in html
    assert "后端已注册" in html
    assert "后端路由齐" in html
    assert "源码链齐" in html
    assert "build:secondary" in html
    assert "不在宿主 bundle" in html
    assert "点头后四步" in html
    assert "five_pages_host_switch.py" in html
    doc = DOC.read_text(encoding="utf-8")
    assert "batch10" in doc
    assert "batch11" in doc
    assert "batch12" in doc
    assert "batch13" in doc
    assert "batch14" in doc
    assert "batch15" in doc
    assert "batch16" in doc
    assert "batch17" in doc
    assert "batch18" in doc
    assert "batch19" in doc
    assert "batch20" in doc
    assert "batch21" in doc
    assert "batch22" in doc
    assert "batch23" in doc
    assert "batch24" in doc
    assert "batch25" in doc
    assert "batch26" in doc
    assert "batch27" in doc
    assert "batch28" in doc
    assert "batch29" in doc
    assert "batch30" in doc
    assert "five_pages_host_switch.py" in doc
