"""scope-check-b guards: shadow/invisible/split-secret/unbounded."""

from src.common.scope_value import (
    clean_latch_table, latch_expiry_or_none, refusal_fields_match,
    route_key_or_none,
)

SECRET = "sk-" + "A" * 30


class EvilStr(str):
    def strip(self, *a):
        raise RuntimeError("hook")


def test_route_shadow_invisible_secret():
    assert route_key_or_none("/a\u00a0b") == "/a b"
    assert route_key_or_none("/cafe\u0301") == "/café"
    assert route_key_or_none("/a\u200bb") is None
    assert route_key_or_none("/a\ufdd0") is None
    assert route_key_or_none("!!!") is None
    assert route_key_or_none(EvilStr("/a")) is None
    assert route_key_or_none(" " * 100000 + "/a") is None
    assert route_key_or_none("/x?k=" + SECRET) is None
    assert route_key_or_none("/x sk- " + "A" * 30) is None
    assert route_key_or_none("/x sk-\u0301" + "A" * 30) is None
    assert route_key_or_none(
        "http://127.0.0.1:19052/api/approvals/pending#abcdef012345")


def test_refusal_shadow_phrase():
    assert refusal_fields_match(403, "lacks the admin\u00a0scope")
    assert refusal_fields_match(403, "lacks the admin\u200bscope")
    assert refusal_fields_match(403, "ｌacks the admin scope")
    assert not refusal_fields_match(403, EvilStr("lacks the admin scope"))
    assert not refusal_fields_match(403.0, "lacks the admin scope")


def test_expiry_bounded():
    assert latch_expiry_or_none(10 ** 400) is None
    assert latch_expiry_or_none(1e308) is None
    assert latch_expiry_or_none(-0.0) == 0.0
    assert str(latch_expiry_or_none(-0.0)) == "0.0"
    assert latch_expiry_or_none(100.0, ceiling=200.0) == 100.0
    assert latch_expiry_or_none(300.0, ceiling=200.0) is None


def test_clean_prefix_and_canonical_dup():
    raw = {f"/bad{i}": "x" for i in range(600)}
    raw["/good"] = 150.0
    assert clean_latch_table(raw, now=100.0) == {"/good": 150.0}
    assert clean_latch_table(
        {"/a b": 1.0, "/a\u00a0b": 2.0}, now=0.0) == {"/a b": 1.0}
    assert clean_latch_table({"/far": 1e308}, now=100.0) == {}

    class EvilDict(dict):
        def items(self):
            raise RuntimeError("hook")

    assert clean_latch_table(EvilDict({"/a": 1.0}), now=0.0) == {"/a": 1.0}


def test_runtime_evil_and_global_admin():
    from src.ai.runtime_scope import (
        Scope, bind_space_scope, push_state, resolve_space_id,
    )
    from src.ai import runtime_scope as rs

    class EvilScope(Scope):
        @property
        def space(self):
            raise RuntimeError("hook")

    try:
        push_state(scope=object.__new__(EvilScope))
        raise AssertionError("evil scope accepted")
    except TypeError:
        pass

    class EvilState:
        @property
        def scope(self):
            raise RuntimeError("hook")

    rs._STATE.set(rs._Node(EvilState(), rs._Change({}, None), None))
    try:
        assert resolve_space_id("space1") is None
    finally:
        rs._STATE.set(None)

    with bind_space_scope("", can_administer=False,
                          owner_id="alice") as scope:
        assert scope.can_administer is False
        assert scope.owner.id == "alice"
    with bind_space_scope("") as scope:
        assert scope.can_administer is True


def test_terminal_evil_and_env_shadow(monkeypatch):
    from src.computer.terminal.scope import TerminalScope, bind_scope
    from src.integrations.openmausbot.admin_scope import admin_scope_enabled

    class EvilTS(TerminalScope):
        @property
        def space_id(self):
            raise RuntimeError("hook")

    try:
        with bind_scope(object.__new__(EvilTS)):
            pass
        raise AssertionError("evil terminal scope accepted")
    except Exception as exc:  # ScopeError, not the hook
        assert "hook" not in str(exc)

    monkeypatch.setenv(
        "JARVIS_OPENMAUSBOT_ADMIN_SCOPE_ENABLED", "true\u200b")
    assert admin_scope_enabled() is True
    monkeypatch.setenv(
        "JARVIS_OPENMAUSBOT_ADMIN_SCOPE_ENABLED", "garbage")
    assert admin_scope_enabled() is False
    monkeypatch.delenv("JARVIS_OPENMAUSBOT_ADMIN_SCOPE_ENABLED")
    assert admin_scope_enabled() is True
