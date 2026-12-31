"""W3 guards: owner-items UI fixes must not relapse (static source checks).

Baseline integration 2745c883b. W1/W2 land the fixes in parallel; these
guards pin the target state, so they may be red until those lines merge:

1. Owner summary also mounts inside the phone detail view
   (ownerSummaryPhDetail in #ph-detail, rendered from the same render
   id array) in compact form (.os-compact keeps the --ctl touch height).
2. Outcome is the single authority for task results: mountFiles reads
   outcome.artifacts (no second collection from detail steps),
   taskSnapshot projects outcome.label/result_text/error and the live
   list no longer self-maps status via TST[t.status] (demo branch may),
   cards-island drops its own BC_TASK_STATUS table, mapTask drops the
   t.summary fallback, and the verification_state null gate sits at all
   three jcVerificationSnap call sites.
3. Human takeover is visible end to end: task-island types humanHold
   and renders the taken-over copy, the detail snapshot projects
   human_hold, onTakeover moves failed tasks back to pending and says
   where the task went, list truncation against total is announced,
   a spaceId mapping failure is surfaced instead of silently empty,
   and desktopDownloadLink no longer points at the YHD releases repo.

Assertions are substring/regex tolerant on purpose: they pin behaviour
and copy, not exact formatting.
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLEAN = ROOT / "ui2-clean" / "index.html"
WORKBENCH = ROOT / "frontend" / "src" / "workbench"


def _author() -> str:
    """index.html minus the bundled islands blob (author code only)."""
    html = CLEAN.read_text("utf-8")
    start = html.index("/*__JARVIS_ISLANDS_START__*/")
    end = html.index("/*__JARVIS_ISLANDS_END__*/")
    return html[:start] + html[end:]


AUTHOR = _author()
TASK_ISLAND = (WORKBENCH / "task-island.tsx").read_text("utf-8")
CARDS_ISLAND = (WORKBENCH / "cards-island.tsx").read_text("utf-8")


def _slice(text: str, start_marker: str, end_marker: str) -> str:
    start = text.index(start_marker)
    end = text.index(end_marker, start)
    return text[start:end]


# ---------------------------------------------------------------- 1 ---
def test_owner_summary_detail_mount_inside_ph_detail():
    section = _slice(AUTHOR, 'id="ph-detail"', 'id="ph-work"')
    assert "ownerSummaryPhDetail" in section


def test_owner_summary_render_array_includes_detail_id():
    arrays = re.findall(r"\[[^\[\]]*ownerSummaryDesk[^\[\]]*\]", AUTHOR)
    assert arrays, "owner summary render id array not found"
    assert any("ownerSummaryPhDetail" in a for a in arrays), arrays


def test_os_compact_keeps_ctl_min_height():
    assert re.search(
        r"[^{}]*\.os-compact[^{}]*\{[^}]*min-height\s*:\s*var\(--ctl\)",
        AUTHOR,
    ), ".os-compact must keep min-height:var(--ctl)"


# ---------------------------------------------------------------- 2 ---
def _mount_files() -> str:
    return _slice(AUTHOR, "function mountFiles", "\nfunction buildConsole")


def test_mount_files_reads_outcome_artifacts():
    body = _mount_files()
    assert re.search(r"outcome\s*\??\.\s*artifacts", body), body[:400]


def test_mount_files_no_steps_second_collection():
    body = _mount_files()
    # Old shape: (c.detail.steps||[]).forEach(st => push st.artifacts).
    assert not re.search(r"\.steps\b", body), "steps re-collection is back"
    assert not re.search(r"\bst\.artifacts\b", body)


def _task_snapshot() -> str:
    return _slice(AUTHOR, "function taskSnapshot()", "\nvar taskBridge")


def test_task_snapshot_projects_outcome_fields():
    body = _task_snapshot()
    for field in ("label", "result_text", "error"):
        assert re.search(r"outcome\s*\??\.\s*" + field + r"\b", body), field


def test_task_list_no_tst_self_mapping_outside_demo():
    body = _task_snapshot()
    for m in re.finditer(r"TST\[t\.status\]", body):
        # Demo branch may keep the local table; live list must use the
        # backend outcome label. A surviving use needs a live/demo
        # guard in its immediate neighbourhood.
        window = body[max(0, m.start() - 300):m.start()]
        assert re.search(r"live\(\)|demo", window), (
            "TST[t.status] self-mapping outside a demo guard: "
            + body[m.start() - 80:m.start() + 40]
        )


def test_cards_island_has_no_own_task_status_table():
    assert "BC_TASK_STATUS" not in CARDS_ISLAND


def test_map_task_no_summary_fallback():
    body = _slice(AUTHOR, "function mapTask", "\nfunction snap()")
    assert "t.summary" not in body, body


def test_verification_state_null_gate_at_three_call_sites():
    calls = [
        m.start()
        for m in re.finditer(r"jcVerificationSnap\s*\(", AUTHOR)
        if "window.jcVerificationSnap=function" not in AUTHOR[m.start() - 30:m.start() + 20]
        and "window.jcVerificationSnap?" not in AUTHOR[m.start() - 30:m.start() + 20]
    ]
    assert len(calls) >= 3, f"expected >=3 verification call sites, got {len(calls)}"
    for pos in calls:
        window = AUTHOR[max(0, pos - 400):pos + 200]
        assert "verification_state" in window and "null" in window, (
            "verification_state null gate missing near call site: "
            + AUTHOR[pos - 120:pos + 80]
        )


# ---------------------------------------------------------------- 3 ---
def test_task_island_human_hold_type_and_copy():
    assert re.search(r"humanHold\??\s*:\s*boolean", TASK_ISLAND)
    assert "已人工接管" in TASK_ISLAND


def test_detail_snapshot_projects_human_hold():
    body = _task_snapshot()
    detail = body[body.index("detail:"):]
    assert re.search(r"humanHold\s*:\s*!{0,2}\s*\w+\.human_hold", detail), (
        "detail snapshot must project human_hold"
    )


def _on_takeover() -> str:
    return _slice(AUTHOR, "onTakeover:function", "\n onCancel:function")


def test_on_takeover_failed_back_to_pending():
    body = _on_takeover()
    assert re.search(r"""["']failed["']""", body), body
    assert re.search(r"""["']pending["']""", body), body


def test_on_takeover_toast_says_where_task_went():
    body = _on_takeover()
    assert re.search(
        r"(note|toast)\b[^;]{0,80}接管[^;]{0,40}"
        r"(待执行|待处理|已转|转到|移到|回到|留在)",
        body,
    ), body


def test_total_truncation_is_announced():
    hint = re.compile(
        r"(仅显示|只显示|显示前|本页显|显最近|还有[^\"'<]{0,12}条未显示"
        r"|未全部显示|截断)"
    )
    data_table = (WORKBENCH / "data-table.tsx").read_text("utf-8")
    in_island = ("total" in TASK_ISLAND and hint.search(TASK_ISLAND)) or (
        "serverTotal" in data_table and "未加载完" in data_table
    )
    snap = _task_snapshot()
    in_snapshot = "total" in snap and hint.search(snap)
    assert in_island or in_snapshot, (
        "truncation against total must be announced to the owner"
    )


def test_space_id_mapping_failure_is_surfaced():
    assert re.search(
        r"空间[^\"'<]{0,8}(映射|对应)[^\"'<]{0,12}(失败|不到|未找到|不存在)"
        r"|映射失败",
        AUTHOR,
    ), "spaceId mapping failure must be shown, not silently empty"


def test_desktop_download_link_not_yhd_releases():
    body = _slice(
        AUTHOR, "function desktopDownloadLink", "\n  function loadConnections"
    )
    assert "YHD/releases" not in body, body
