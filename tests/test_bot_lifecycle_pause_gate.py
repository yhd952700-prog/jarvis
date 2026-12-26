"""UI 暂停（permission_center）必须阻断聊天派工，与 ops 面一致。"""
import inspect

from src.gateway import chat


def test_dispatch_block_reads_permission_center_paused():
    src = inspect.getsource(chat._enforce_takeover_dispatch_block)
    assert "get_agent_permission" in src
    assert "permission_center_api" in src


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
