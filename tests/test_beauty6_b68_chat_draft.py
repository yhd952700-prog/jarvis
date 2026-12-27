"""beauty6-b68 guards: chat draft survives refresh / employee switch.

Logic item 074 (refresh must not lose drafts): the desk (#input) and
phone (#phInput) composers had no draft persistence at all, so typed
but unsent text vanished on refresh or employee switch, and the two
inputs did not even mirror each other. Drafts are now saved per
employee in localStorage on every input, restored when the selected
employee changes (never overwriting programmatic inserts such as
reply-quote / @mention within the same employee), and cleared on send.
Shape unchanged, no visual change.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOST = ROOT / "ui2-clean/index.html"
DOC = ROOT / "docs/MASTER-186-CHECKLIST-20261227.md"


def _seg():
    host = HOST.read_text(encoding="utf-8")
    assert "beauty6-b68" in host
    return host.split("beauty6-b68", 1)[1][:2600]


def test_draft_saved_per_employee_and_mirrored():
    seg = _seg()
    assert "jarvis-chat-drafts-v1" in seg
    assert "localStorage.setItem" in seg
    assert '"#phInput"' in seg and '"#input"' in seg


def test_draft_restore_only_on_employee_change():
    seg = _seg()
    assert "__jcDraftSel" in seg
    assert "jcDraftRestore" in seg


def test_draft_cleared_on_send():
    host = HOST.read_text(encoding="utf-8")
    assert 'inp.value="";jcDraftClear();sendCore(t)' in host


def test_checklist_progress_recorded_not_claimed_done():
    text = DOC.read_text(encoding="utf-8")
    assert "b68" in text
    assert "- [ ] 074" in text  # partial: chat draft only, not claimed done
