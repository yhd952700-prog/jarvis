"""UI 暂停（permission_center）必须阻断聊天派工，与 ops 面一致。"""
import inspect

from src.gateway import chat


def test_dispatch_block_reads_permission_center_paused():
    src = inspect.getsource(chat._enforce_takeover_dispatch_block)
    assert "dispatch_block" in src
    import src.ai.takeover_gate as gate
    gsrc = inspect.getsource(gate)
    assert "get_agent_permission" in gsrc
    assert "bot_governance_paused" in gsrc


def test_permission_paused_blocks_dispatch(monkeypatch):
    class FakeStore:
        def takeover_of(self, bot_id):
            return None

        def is_paused(self, bot_id):
            return False

    class FakePermStore:
        def get_agent_permission(self, bot_id):
            return {"paused": True}

    class FakeService:
        store = FakePermStore()

    monkeypatch.setattr(chat, "_workbench_bot_id", lambda sid: "bot-1")
    import src.ai.ops_console as ops
    import src.gateway.permission_center_api as pc

    monkeypatch.setattr(ops, "get_ops_store", lambda: FakeStore())
    monkeypatch.setattr(pc, "get_service", lambda: FakeService())

    class Req:
        session_id = "s1"

    try:
        chat._enforce_takeover_dispatch_block(Req())
        raise AssertionError("paused bot must be blocked")
    except Exception as exc:  # HTTPException 423
        assert getattr(exc, "status_code", None) == 423


def _patch_unpaused(monkeypatch):
    class FakeStore:
        def takeover_of(self, bot_id):
            return None

        def is_paused(self, bot_id):
            return False

    class FakePermStore:
        def get_agent_permission(self, bot_id):
            return {"paused": False}

    class FakeService:
        store = FakePermStore()

    monkeypatch.setattr(chat, "_workbench_bot_id", lambda sid: "bot-1")
    import src.ai.ops_console as ops
    import src.gateway.permission_center_api as pc

    monkeypatch.setattr(ops, "get_ops_store", lambda: FakeStore())
    monkeypatch.setattr(pc, "get_service", lambda: FakeService())


class _Req:
    session_id = "s1"


def test_governance_bot_paused_blocks_dispatch(monkeypatch):
    _patch_unpaused(monkeypatch)
    import src.ai.governance_control as gov

    monkeypatch.setattr(gov, "bot_governance_paused", lambda bot_id: True)
    try:
        chat._enforce_takeover_dispatch_block(_Req())
        raise AssertionError("governance-paused bot must be blocked")
    except Exception as exc:
        assert getattr(exc, "status_code", None) == 423


def test_governance_helper_only_bot_pause_not_global_or_estop(tmp_path):
    from src.ai.governance_control import GovernanceControl, bot_governance_paused

    ctl = GovernanceControl(tmp_path / "gov.json")
    assert bot_governance_paused("bot-1", control=ctl) is False
    ctl.pause(scope="all", actor="owner", reason="外出")
    # 定版: Owner 纯文本聊天可继续,全局暂停不经此面拦聊天
    assert bot_governance_paused("bot-1", control=ctl) is False
    ctl.resume(scope="all", actor="owner", owner=True)
    ctl.pause(scope="bot", target="bot-1", actor="owner", reason="停")
    assert bot_governance_paused("bot-1", control=ctl) is True
    assert bot_governance_paused("bot-2", control=ctl) is False


def test_workbench_paused_includes_governance(monkeypatch):
    import src.ai.governance_control as gov
    import src.gateway.permission_center_api as pc
    from src.gateway import workbench

    class FakePermStore:
        def get_agent_permission(self, bot_id):
            return {"paused": False}

    class FakeService:
        store = FakePermStore()

    monkeypatch.setattr(pc, "get_service", lambda: FakeService())
    monkeypatch.setattr(gov, "bot_governance_paused", lambda bot_id: True)
    assert workbench._bot_paused("bot-1") is True
