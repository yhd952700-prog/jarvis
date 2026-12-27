"""Owner four-scenario registered 6-item fix guards (2026-12-25).

1. Unconnected-model banner is in-flow (was fixed top:72 overlay
   covering the mobile five-cell strip and session/export keys).
2. Right-zone permission/approval settle: permSyncAll runs after
   liveBoot loads the roster (the 600ms eval timer ran on an empty
   list) and non-live/Jarvis paths settle honestly, never hang on
   the syncing placeholder.
3. Right-zone task empty copy states the per-employee scope (work
   page may still list unassigned tasks); load errors surface.
4. Recovery-code entry in Settings system group wired to the one
   surviving backend endpoint POST /v1/accounts/recovery/local
   (rotate/reset were deleted with zero-account, 404); honest copy,
   inline confirm, code cleared from the page after 60s.
5. Mobile task table keeps a minimum width with horizontal scroll
   and a title-column floor (title was squeezed to one char wide).
6. Failed-row status and error render on separate lines in both
   the work table and the right-zone task card.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "ui2-clean" / "index.html"
MIRROR = ROOT / "ui2-workbench" / "index.html"
WB = ROOT / "frontend" / "src" / "workbench"


def _index():
    return INDEX.read_text(encoding="utf-8")


def test_mirror_in_sync():
    assert INDEX.read_bytes() == MIRROR.read_bytes()


def test_banner_in_flow_not_overlay():
    s = _index()
    css = s[: s.index("</style>")]
    assert "body{display:flex;flex-direction:column;height:100dvh}" in css
    assert "body>.app{flex:1 1 auto;min-height:0;height:auto}" in css
    assert "body.mobile>.phone{flex:1 1 auto;min-height:0;height:auto;width:100%}" in css
    assert ("body>#liveBanner{position:static;transform:none;flex:none;"
            "margin:var(--sp-2) auto 0}") in css


def test_perm_sync_settles_after_roster_load():
    s = _index()
    assert "window.permSyncAll=permSyncAll;" in s
    boot = s[s.index("async function liveBoot()"):]
    boot = boot[: boot.index("async function liveLoadHistory")]
    assert "if(window.permSyncAll)permSyncAll();" in boot
    # ci8: fix J 降噪后现行未同步诚实文案 (连接后同步)
    assert "权限未同步（连接后同步）" in s
    assert "审批未同步（连接后同步）" in s
    # placeholder only as the initial mapBot value (last-known
    # first, ci8), settled by sync
    assert s.count('permProfile: (permLastKnown[String(bot.id)]||{})'
                   '.permProfile||"同步中…"') == 1


def test_right_zone_task_copy_scope_and_error():
    cards = (WB / "cards-island.tsx").read_text(encoding="utf-8")
    assert "这位员工还没有被指派任务。派一个任务后，这里只显示这位员工的任务。" in cards
    assert "还没有任务。派出的任务会显示在这里。" not in cards
    assert 'title="任务读取失败"' in cards and "text={snap.error}" in cards  # beauty4批2 ErrorRetry统一
    assert 'error:c.err||""' in _index()


def test_recovery_entry_wired_to_surviving_endpoint():
    s = _index()
    assert 'request("/v1/accounts/recovery/local"' in s
    assert "recoveryLocal: recoveryLocal," in s
    assert "recovery/rotate" not in s and "recovery/reset" not in s
    assert 'kind==="recovery"' in s
    assert "inlineConfirm(" in s[s.index('kind==="recovery"') - 200:
                                 s.index('kind==="recovery"') + 200]
    settings = (WB / "settings-island.tsx").read_text(encoding="utf-8")
    assert 'label="恢复码"' in settings
    assert 'viewBtn("recovery", "在本机取码")' in settings
    assert "后端已无重新生成入口" in settings


def test_mobile_table_title_floor():
    css = _index()
    css = css[: css.index("</style>")]
    assert "body.mobile .jc-table{min-width:620px}" in css
    assert ".jc-table .work-task-open{min-width:150px}" in css


def test_failed_row_status_error_split():
    task = (WB / "task-island.tsx").read_text(encoding="utf-8")
    assert 'className="jc-task-status"' in task
    assert 'className="jc-task-err"' in task
    cards = (WB / "cards-island.tsx").read_text(encoding="utf-8")
    assert 'className="bc-task-err"' in cards
    assert '" · " + t.error' not in cards
    css = _index()
    assert ".jc-task-err{display:block" in css


def test_i18n_new_copy_present():
    en = json.loads((WB / "locales" / "en.json").read_text(encoding="utf-8"))
    for key in (
        "这位员工还没有被指派任务。派一个任务后，这里只显示这位员工的任务。",
        "恢复码", "在本机取码", "权限未同步（连接后同步）",
        "审批未同步（连接后同步）",
    ):
        assert en.get(key), key
