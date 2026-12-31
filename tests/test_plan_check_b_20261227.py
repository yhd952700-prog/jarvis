"""plan-check-b guards: LLM decomposer residual shapes."""
from src.ai.llm_decomposer import LLMTaskDecomposer as D
from src.ai.llm_decomposer import _redact_raw


class _Inner:
    agent_ids = []

    def decompose(self, goal):
        return []


def _mk(**kw):
    return D(_Inner(), generator=lambda p: "[]", **kw)


def test_roster_bare_strings_and_containers():
    d = _mk(employee_provider=lambda: [
        {"name": "小王", "role": "整理", "capabilities": "file_write",
         "agent_ids": "agent-1"},
        {"name": ["evil-secret"], "role": {"k": "s3cr3t"},
         "capabilities": [{"x": 1}], "agent_ids": [{"a": "s3cr3t"}]},
        {"name": "N" * 5000, "role": "R" * 5000,
         "capabilities": ["c" * 5000], "agent_ids": ["a" * 5000]},
        {"name": "小李", "capabilities": None, "agent_ids": ["agent-2"]},
    ])
    roster = d._employee_roster()
    assert [r["name"] for r in roster] == ["小王", "小李"]
    assert roster[0]["capabilities"] == ["file_write"]
    assert roster[0]["agent_ids"] == ["agent-1"]
    assert "s3cr3t" not in repr(roster)


def test_allowed_capabilities_shapes():
    assert _mk(capability_provider=lambda: "file_write") \
        ._allowed_capabilities() == {"file_write"}
    got = _mk(capability_provider=lambda: [
        ["x"], "file_write", 123, None, "network_bus"]) \
        ._allowed_capabilities()
    assert got == {"file_write", "network_bus"}


def test_space_and_deterministic_and_metadata():
    assert "s3cr3t" not in _mk(space_id={"k": "s3cr3t"}) \
        ._expected_space_id()

    class T:
        capability_id = "file_write"
        inputs = "path"

    assert D._deterministic_plan_is_executable(
        [T()], {"file_write"}) is False

    class G:
        id = {"k": "s3cr3t"}
        natural_language = "hi"
        metadata = "x"
        scope = None

    assert _mk().decompose(G()) == []


def test_redact_secret_forms():
    out = _redact_raw(
        "api_key=abc123secret password: hunter2 "
        "{'token':'xyzsecret'} Bearer abc.def")
    for secret in ("abc123secret", "hunter2", "xyzsecret", "abc.def"):
        assert secret not in out
    assert "s3cr3t" not in _redact_raw({"k": "s3cr3t"})
