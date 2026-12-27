"""fe-suggest-b: one data table (task/usage/audit) + calendar timeline.

Contract: TanStack Table is the sole table engine and FullCalendar the
sole calendar engine (both MIT, declared + NOTICE + SBOM); the three
surfaces share DataTable; calendar events come from the real adapter
snapshot; no second hand-written table/calendar, no HTML-string
channel, morphology (menu / usage-in-settings) untouched.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")
WB = ROOT / "frontend/src/workbench"


def _author():
    m = re.search(r"/\*__JARVIS_ISLANDS_START__\*/(.*?)/\*__JARVIS_ISLANDS_END__\*/",
                  HTML, re.S)
    assert m, "islands bundle markers missing"
    return HTML[:m.start()] + HTML[m.end():], m.group(1)


def test_declared_mit_dependencies():
    pkg = json.loads((ROOT / "frontend/package.json").read_text())
    deps = pkg["dependencies"]
    assert deps["@tanstack/react-table"].startswith("^8.")
    for name in ("@fullcalendar/core", "@fullcalendar/react",
                 "@fullcalendar/daygrid", "@fullcalendar/list"):
        assert deps[name].lstrip("^").startswith("6."), name  # merge pin 6.1.22 exact
    # Dependabot #1 bumped daygrid/list only; peer ~6.1.22 broke npm
    # install. All four must stay version-aligned (2026-12-26).
    fc = {deps[n] for n in ("@fullcalendar/core", "@fullcalendar/react",
                            "@fullcalendar/daygrid", "@fullcalendar/list")}
    assert len(fc) == 1, fc
    notice = (ROOT / "NOTICE.md").read_text(encoding="utf-8")
    assert "TanStack Table" in notice and "FullCalendar" in notice
    assert "MIT License, Copyright" in notice
    # Frontend npm 登记面是 oss-registry.yaml（category=frontend）+
    # SBOM（generate_sbom FRONTEND_COMPONENTS），不是
    # LICENSE-INVENTORY（其口径=requirements.txt Python 钉，count
    # == 钉数，见 test_e21_license_inventory）；六包（含传递依赖
    # table-core，2026-12-22 CI L 片补登记）两面都须 MIT 在位。
    registry = (ROOT / "oss-registry.yaml").read_text(encoding="utf-8")
    sbom = json.loads(
        (ROOT / "docs/compliance/sbom-cyclonedx.json").read_text())
    comps = {c["name"]: c for c in sbom["components"]}
    for name in ("@tanstack/react-table", "@tanstack/table-core",
                 "@fullcalendar/core", "@fullcalendar/react",
                 "@fullcalendar/daygrid", "@fullcalendar/list"):
        block = re.search(
            r'- name: "?' + re.escape(name) + r'"?\n'
            r'(?:.*\n)*?    license: (\S+)', registry)
        assert block and block.group(1) == "MIT", name
        licenses = [lic["license"]["id"]
                    for lic in comps[name]["licenses"]]
        assert licenses == ["MIT"], name
    inv = json.loads((ROOT / "compliance/LICENSE-INVENTORY.json").read_text())
    assert inv["count"] == len(inv["items"])


def test_single_table_authority_shared_by_three_surfaces():
    table = (WB / "data-table.tsx").read_text(encoding="utf-8")
    assert "@tanstack/react-table" in table
    for feat in ("getSortedRowModel", "getFilteredRowModel",
                 "getPaginationRowModel", "rowSelection", "bulkActions"):
        assert feat in table, feat
    for island in ("task-island.tsx", "model-usage-island.tsx",
                   "settings-island.tsx"):
        src = (WB / island).read_text(encoding="utf-8")
        assert 'from "./data-table"' in src, island
        assert "<DataTable" in src, island
    # Negative: no other island imports a table engine or hand-rolls <table>.
    for path in WB.glob("*.tsx"):
        src = path.read_text(encoding="utf-8")
        if path.name not in ("data-table.tsx", "rich-text.tsx", "file-preview-chunk.tsx"):  # rich-text renders GFM markdown tables, not a data-table surface
            assert "<table" not in src, path.name
            assert "react-table" not in src, path.name
    # Old hand-written task list / usage rows are gone.
    task = (WB / "task-island.tsx").read_text(encoding="utf-8")
    assert "work-row" not in task.split("taskColumns")[0].split("TaskList")[1]
    usage = (WB / "model-usage-island.tsx").read_text(encoding="utf-8")
    assert "rows.map((r, i)" not in usage


def test_bulk_actions_route_through_adapter():
    author, _ = _author()
    assert "onBatchCancel" in author
    # fe28: bulk cancel routes through the single setTaskStatus channel
    assert 'JarvisAdapter.setTaskStatus(id,"cancelled",spaceId())' in author
    assert "batchcancel" in author  # two-step confirm kept
    task = (WB / "task-island.tsx").read_text(encoding="utf-8")
    assert "批量取消" in task and "CANCELLABLE.includes(t.status)" in task


def test_calendar_timeline_real_adapter_data():
    cal = (WB / "calendar-island.tsx").read_text(encoding="utf-8")
    assert "@fullcalendar/react" in cal and "listPlugin" in cal
    assert "dayGridPlugin" in cal and "zh-cn" in cal
    author, bundle = _author()
    assert "renderCalendarIsland" in author and "calendarSnapshot" in author
    for call in ("JarvisAdapter.listRoutines", "JarvisAdapter.listTasks",
                 "JarvisAdapter.listApprovalRequests"):
        assert call in author, call
    assert "next_run_at" in author and "expires_at" in author
    # Demo never fabricates approvals.
    assert "if(live())(st.calApprovals" in author
    assert "renderCalendarIsland" in bundle


def test_audit_rows_privacy_shape():
    author, _ = _author()
    # ci-i: audit snapshot assembly in host-settings lazy asset.
    author += (ROOT / "ui2-clean/assets/host-settings.js") \
        .read_text(encoding="utf-8")
    assert "auditRows" in author
    # Only action/category/time leave the host; no actor/target names.
    seg = author.split("auditRows:")[1][:700]
    for banned in ("actor", "operator", "target", "user_id", "member_id"):
        assert banned not in seg, banned
    settings = (WB / "settings-island.tsx").read_text(encoding="utf-8")
    assert '<DataTable ariaLabel="审计日志表" data={o.auditRows}' in settings


def test_counts_and_morphology_held():
    author, _ = _author()
    # ci-g 2026-12-21: Living3D overlay (定版恢复) is host author code:
    # 5 innerHTML (static template/clear) + 7 !important exact-locked (ci-ddA beauty2 batch5 calendar +3),
    # any growth still fails.
    assert author.count("innerHTML") == 7
    assert author.count("data-act") == 0
    assert author.count("addEventListener") == 3  # DOMContentLoaded + JarvisClean.on dispatch + batchC adv fold toggle (2fb383c02), exact-locked
    assert author.count("!important") == 10
    for src_name in ("data-table.tsx", "calendar-island.tsx"):
        src = (WB / src_name).read_text(encoding="utf-8")
        assert "dangerouslySetInnerHTML" not in src
        assert "<style" not in src
    # Usage stays in settings: usage island not mounted from work tabs.
    # Calendar is a first-level entry (Hughes 2026-12-26 决策②),
    # no longer a work tab; its title switch stays wired.
    assert '["calendar","日历"]' not in author
    assert 'st.tab==="calendar"?"日历":"工作"' in author
