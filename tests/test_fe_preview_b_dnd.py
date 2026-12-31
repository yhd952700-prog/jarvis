"""fe-preview B: drag-and-drop task organisation contract.

@dnd-kit/core is the single drag authority; task reassign/status
save through the real POST /v1/tasks/batch face, employee-to-Space
reuses the bot-menu updateEmployee face, and execution/verification
statuses are never manual drop targets.
"""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
TASK = (ROOT / "frontend/src/workbench/task-island.tsx").read_text("utf-8")
ORG = (ROOT / "frontend/src/workbench/org-stage-island.tsx").read_text("utf-8")
SHARED = (ROOT / "frontend/src/workbench/dnd-shared.ts").read_text("utf-8")
HOST = (ROOT / "ui2-clean/index.html").read_text("utf-8")
PKG = json.loads((ROOT / "frontend/package.json").read_text("utf-8"))


def test_dnd_kit_is_the_single_drag_authority():
    assert PKG["dependencies"]["@dnd-kit/core"] == "6.3.1"
    for src in (TASK, ORG):
        assert 'from "@dnd-kit/core"' in src
        assert "useDraggable" in src and "useDroppable" in src
    assert "KeyboardSensor" in SHARED and "PointerSensor" in SHARED
    # No hand-written HTML5 drag in the islands.
    for src in (TASK, ORG):
        assert "draggable=" not in src and "onDragStart={" not in src.replace(
            "onDragStart={onDragStart}", "")


def test_task_drag_saves_through_real_batch_face():
    assert 'action:"assign",assignee_type:"employee"' in HOST
    assert 'action:"set_status",status:status' in HOST
    # Per-item batch results are checked, never fake success.
    assert 'r.status!=="ok"' in HOST
    assert "onReassign" in TASK and "onSetStatus" in TASK
    # Optimistic card rolls back on a rejected save.
    assert "delete next[task.id]" in TASK


def test_system_statuses_are_not_drop_targets():
    for status in ("running", "reviewing", "completed", "failed"):
        assert f'{status}: []' in TASK or f'{status}: ["cancelled"]' in TASK
    assert 'pending_assignment: ["pending", "cancelled"]' in TASK
    assert "不能拖动改成这个状态" in TASK


def test_employee_drag_reuses_menu_move_face():
    assert "onMoveEmployee" in ORG
    assert "window.jcMoveEmployeeTo=moveEmployeeTo" in HOST
    assert "function moveTo(companyId){close();moveEmployeeTo(curId,companyId)}" in HOST
    assert HOST.count("JarvisAdapter.updateEmployee(e.id,f,e.updatedAt)") == 1


def test_keyboard_alternatives_stay():
    assert "改派给…" in TASK and "改状态…" in TASK
    assert "移至" in (ROOT / "frontend/src/workbench/menus-island.tsx").read_text("utf-8")


def test_sbom_notice_registered():
    registry = (ROOT / "oss-registry.yaml").read_text("utf-8")
    assert '"@dnd-kit/core"' in registry and "6.3.1" in registry
    notice = (ROOT / "NOTICE.md").read_text("utf-8")
    assert "@dnd-kit/core 6.3.1" in notice
    assert (ROOT / "packaging/licenses/dnd-kit-MIT.txt").exists()
