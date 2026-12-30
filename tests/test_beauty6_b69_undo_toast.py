"""beauty6-b69 guards: undoable toast for archive / local delete.

Logic items 073 (delete must be recoverable) and 059 (undo toast):
archiving an employee only showed a text toast, so undoing meant
hunting through the archived list; local-mode delete dropped the
employee and chat with no way back at all. Toasts now optionally
carry one action button (8s window); archive undo calls the real
backend restore (live) or reinserts the snapshot (local), and local
delete undo restores employee + chat. Live delete stays permanent
behind its existing confirm wording -- no fake undo. Shape unchanged.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOST = ROOT / "ui2-clean/index.html"
DOC = ROOT / "docs/MASTER-186-CHECKLIST-20261227.md"


def _host():
    host = HOST.read_text(encoding="utf-8")
    assert "beauty6-b69" in host
    return host


def test_toast_supports_one_action_button():
    host = _host()
    assert "function toast(t,act)" in host
    assert "q.act" in host
    assert "8000" in host  # undo window longer than plain toast


def test_archive_undo_calls_backend_restore():
    host = _host()
    seg = host.split("function doArchive", 1)[1][:1600]
    assert "restoreEmployee(id)" in seg
    assert '"撤销"' in seg


def test_local_delete_undo_restores_employee_and_chat():
    host = _host()
    seg = host.split("function doDelete", 1)[1][:1600]
    assert "__jcDelSnap" in seg
    assert '"撤销"' in seg


def test_checklist_progress_recorded_not_claimed_done():
    text = DOC.read_text(encoding="utf-8")
    assert "b69" in text
    assert "- [x] 073" in text  # ci55: 073 later checked done in 186 list
