"""grant-check-i2 20261228: namespace/invisible/secret residuals."""
from src.common.grant_value import grant_id_or_none
from src.common.permission_value import (
    actor_or_none, declared_operation_texts, detail_or_none,
    evaluation_or_none, grants_or_empty, id_or_none, name_or_none,
    rules_or_empty, title_or_none, tool_name_or_none)

SECRET = "sk-" + "A" * 32


def test_grant_namespace_and_invisible_second_identity():
    for bad in ("agent:alice", "bot:alice", "space:alice",
                "owner:alice", "system:alice", "human/alice",
                "ａｇｅｎｔ：alice", "alice\u20d0"):
        assert grant_id_or_none(bad) is None, bad
    assert grant_id_or_none("café") == "café"
    assert grant_id_or_none("中文") == "中文"
    assert grant_id_or_none("llama3:8b") == "llama3:8b"
    assert grant_id_or_none("marketing emails") == "marketing emails"


def test_permission_id_actor_reserved_namespace_secret():
    for bad in ("agent:alice", "null", "ｎｕｌｌ", "alice\u20d0",
                SECRET):
        assert id_or_none(bad) is None, bad
    assert id_or_none("alice") == "alice"
    assert id_or_none("café") == "café"
    for bad in ("null", "agent:alice", "\u0430lice",
                "alice\u20d0", SECRET):
        assert actor_or_none(bad) is None, bad
    assert actor_or_none("Alice Smith") == "Alice Smith"
    assert actor_or_none("system") == "system"


def test_permission_text_secret_bidi_reserved():
    assert name_or_none("null") is None
    assert name_or_none(SECRET) is None
    assert name_or_none("我的配置") == "我的配置"
    assert title_or_none(SECRET) is None
    assert title_or_none("批准删除") == "批准删除"
    assert detail_or_none(SECRET) is None
    assert detail_or_none("hi\u202eevil") is None
    assert detail_or_none("正常详情\n第二行") == "正常详情\n第二行"
    assert tool_name_or_none("tool\u20d0") is None
    assert tool_name_or_none(SECRET) is None
    assert tool_name_or_none("mcp:search") == "mcp:search"


def test_evil_containers_and_shadow_permissive_state():
    class EvilDict(dict):
        def items(self):
            return [("payment", "x")]

    class EvilList(list):
        def __iter__(self):
            return iter(["payment"])

    class EvilStr(str):
        pass

    assert declared_operation_texts(EvilDict()) == []
    assert declared_operation_texts(EvilList()) == []
    assert declared_operation_texts(EvilStr("payment")) == []
    assert declared_operation_texts(["payment"]) == ["payment"]
    assert evaluation_or_none(EvilDict(allowed=True)) is None
    assert evaluation_or_none({"allowed": True})["allowed"] is True
    # Shadow spelling must not grant / auto; protective deny folds.
    assert grants_or_empty(
        {"files": {"read": "granted\u20d0"}},
        {"files": ["read"]})["files"]["read"] == "denied"
    assert rules_or_empty({"delete": "auto\u20d0"}) == {}
    assert rules_or_empty({"delete": "deny\u20d0"}) == {"delete": "deny"}
