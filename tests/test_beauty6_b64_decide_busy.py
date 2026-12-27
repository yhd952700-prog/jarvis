"""beauty6-b64 guards: approval/session/room mutating acts must not double-fire.

permDecideApproval had no in-flight state at all: double-clicking
approve, or approve-then-reject before settle, fired two decisions.
Session acts (rename/delete/compact/undo/end) and shared-room acts
(create/send/handoff) set busy but never checked it, so a second
click before the island rerendered disabled buttons re-fired the
mutation (duplicate thread/message, double undo). Host is the sole
authority: drop re-entry while busy, release on settle.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _host():
    return (ROOT / "ui2-clean/index.html").read_text(encoding="utf-8")


def _body(src, sig, span=1400):
    start = src.index(sig)
    return src[start:start + span]


def test_perm_decide_drops_reentry_and_releases():
    body = _body(_host(), "function permDecideApproval(requestId,ok){")
    assert "beauty6-b64" in body
    guard = body.index("if(permDecideBusy)")
    call = body.index("JarvisAdapter.decideApprovalRequest")
    assert guard < call
    assert "上一条审批决定还在处理" in body
    assert "permDecideBusy=requestId;" in body
    # success and failure paths both release
    assert body.count('permDecideBusy="";') >= 2


def test_session_acts_check_busy_before_adapter():
    src = _host()
    for sig, call in [
        ("onRename:(id,title)=>{", "JarvisAdapter.renameChatSession"),
        ("onDelete:id=>{", "JarvisAdapter.deleteChatSession"),
        ("onCompact:id=>{", "JarvisAdapter.compactChatSession"),
        ("onUndoLast:id=>{", "JarvisAdapter.undoLastTurn"),
        ("onEnd:id=>{", "JarvisAdapter.endChatSession"),
    ]:
        body = _body(src, sig, 700)
        assert "beauty6-b64" in body, sig
        assert body.index("if(sessionState.busy)") < body.index(call), sig
        assert "上一条会话操作还在处理" in body, sig


def test_room_acts_check_busy_before_adapter():
    src = _host()
    for sig, call in [
        ("window.jcCreateShared=function(title,names){",
         "JarvisAdapter.createSharedThread"),
        ("window.jcSendShared=function(text){",
         "JarvisAdapter.sendSharedThreadMessage"),
        ("window.jcHandoffShared=function(toBot){",
         "JarvisAdapter.handoffSharedThread"),
    ]:
        body = _body(src, sig, 700)
        assert "beauty6-b64" in body, sig
        assert body.index("if(roomState.busy)") < body.index(call), sig
        assert "上一条共享话题操作还在处理" in body, sig


def test_both_entries_in_sync():
    host = _host()
    wb = (ROOT / "ui2-workbench/index.html").read_text(encoding="utf-8")
    assert host == wb
