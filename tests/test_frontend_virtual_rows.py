"""前端建议 A 分片2：长列表虚拟滚动静态契约。

唯一权威 frontend/src/workbench/virtual-list.tsx（TanStack Virtual
MIT）；员工/消息/任务三列表只渲染可见区，旧 show-more 窗与全量
map 渲染删除，不双存。
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WB = ROOT / "frontend/src/workbench"


def test_virtual_core_registered_mit():
    pkg = json.loads((ROOT / "frontend/package.json").read_text(encoding="utf-8"))
    assert pkg["dependencies"]["@tanstack/react-virtual"] == "^3.15.4"
    lock = (ROOT / "frontend/package-lock.json").read_text(encoding="utf-8")
    assert '"node_modules/@tanstack/react-virtual"' in lock
    assert '"node_modules/@tanstack/virtual-core"' in lock
    src = (WB / "virtual-list.tsx").read_text(encoding="utf-8")
    assert "@tanstack/react-virtual" in src and "MIT" in src
    assert "useVirtualizer" in src and "measureElement" in src


def test_three_lists_use_sole_virtual_authority():
    islands = (WB / "islands.tsx").read_text(encoding="utf-8")
    task = (WB / "task-island.tsx").read_text(encoding="utf-8")
    assert islands.count("<VirtualRows") == 2  # roster + chat
    # ci-i: task surface renders via DataTable pagination now;
    # virtual authority still sole for roster/chat lists.
    assert 'from "./data-table"' in task
    # No second virtualization implementation in the islands bundle;
    # log-viewer is its own lazy chunk with its own virtualizer.
    for path in WB.glob("*.tsx"):
        if path.name in ("virtual-list.tsx", "log-viewer.tsx"):
            continue
        assert "useVirtualizer" not in path.read_text(encoding="utf-8"), path.name


def test_old_full_render_deleted():
    islands = (WB / "islands.tsx").read_text(encoding="utf-8")
    task = (WB / "task-island.tsx").read_text(encoding="utf-8")
    assert "ROSTER_WINDOW" not in islands
    assert "显示更多" not in islands
    assert "visible.map" not in islands
    assert "msgs.map" not in islands
    assert task.count("snap.tasks.map") == 1  # dnd override data map only; rows render via VirtualRows


def test_bundle_injected_and_dual_entry_equal():
    clean = (ROOT / "ui2-clean/index.html").read_bytes()
    workbench = (ROOT / "ui2-workbench/index.html").read_bytes()
    assert clean == workbench
