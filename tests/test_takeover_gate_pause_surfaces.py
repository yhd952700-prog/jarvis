"""permission/governance 暂停须经 takeover_gate 阻断全部派工面。"""
import src.ai.ops_console as ops


class _Ops:
    def takeover_of(self, bot_id):
        return None

    def is_paused(self, bot_id):
        return False


def _patch(monkeypatch, perm_paused=False, gov_paused=False):
    monkeypatch.setattr(ops, "get_ops_store", lambda: _Ops())
    import src.gateway.permission_center_api as pc
    import src.ai.governance_control as gov

    class S:
        store = type("P", (), {
            "get_agent_permission": staticmethod(
                lambda bot_id: {"paused": perm_paused})})()

    monkeypatch.setattr(pc, "get_service", lambda: S())
    monkeypatch.setattr(gov, "bot_governance_paused",
                        lambda bot_id: gov_paused)


def test_permission_paused_blocks_all_faces(monkeypatch):
    _patch(monkeypatch, perm_paused=True)
    from src.ai.takeover_gate import dispatch_block
    block = dispatch_block("bot-1")
    assert block and block["paused"] and not block["taken_over"]


def test_governance_paused_blocks_all_faces(monkeypatch):
    _patch(monkeypatch, gov_paused=True)
    from src.ai.takeover_gate import assert_dispatch_allowed, DispatchBlockedError
    try:
        assert_dispatch_allowed("bot-1")
        raise AssertionError("must block")
    except DispatchBlockedError as exc:
        assert exc.status_code == 423


def test_unpaused_allowed(monkeypatch):
    _patch(monkeypatch)
    from src.ai.takeover_gate import dispatch_block
    assert dispatch_block("bot-1") is None


def test_chat_gate_uses_shared_authority():
    import inspect
    from src.gateway import chat
    src = inspect.getsource(chat._enforce_takeover_dispatch_block)
    assert "dispatch_block" in src
