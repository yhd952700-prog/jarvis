"""identity-check 2026-12-26: identity body judgement.

Permissions/scope/metadata/display_name write faces, legacy bad
rows, gateway read view. Principal naming itself is
principal-check's authority and is not retested here.
"""
import pytest

from src.common.identity_value import (
    display_name_or_none, metadata_or_none, permission_or_none,
    permissions_or_empty, permissions_or_none, scope_name_or_none)
from src.kernels.identity import (
    AgentIdentity, IdentityManager, IdentityScope)
from src.kernels.identity._persistence import (
    _decode_permissions, _normalize_account_record)


@pytest.fixture
def manager(tmp_path, monkeypatch):
    monkeypatch.setenv("AUDIT_DB_PATH", str(tmp_path / "audit.sqlite3"))
    monkeypatch.setenv("JARVIS_HUMAN_IDENTITIES_FILE",
                       str(tmp_path / "humans.json"))
    monkeypatch.setenv("JARVIS_HUMAN_IDENTITIES_INTEGRITY_" + "K" + "EY", "9f2c7a41b8e05d63" + "c1a94f27e6b30d58")
    return IdentityManager()


def test_permission_judgement():
    assert permission_or_none(" read:security ") == "read:security"
    # ci32-backup: the exact legacy root token "*" is a stored
    # literal (never wildcard-expanded); shadow spellings refuse.
    assert permission_or_none("*") == "*"
    assert permission_or_none(" * ") == "*"
    assert permission_or_none("\uff0a") is None
    assert permissions_or_none({"*"}) == {"*"}
    assert permissions_or_empty(["*"]) == {"*"}
    for bad in ("", "  ", "a\nb", "a\x00b", "a\u202eb", "x" * 129,
                123, True, None, ["read"], "a\ud800b"):
        assert permission_or_none(bad) is None, bad


def test_permissions_collection_never_string_chars():
    assert permissions_or_none(None) == set()
    assert permissions_or_none({"read", " write "}) == {"read", "write"}
    # A bare string is not a collection of one-char permissions.
    assert permissions_or_none("readwrite") is None
    assert permissions_or_none(b"read") is None
    assert permissions_or_none({"read": True}) is None
    assert permissions_or_none(["read", 123]) is None
    assert permissions_or_none(["read", "a\nb"]) is None
    assert permissions_or_none([f"p{i}" for i in range(300)]) is None
    # Legacy read face: valid entries only, never str()-ified.
    assert permissions_or_empty(["read", 123, None, ["x"], "a\nb"]) == {"read"}
    assert permissions_or_empty("admin") == set()
    assert permissions_or_empty(123) == set()


def test_scope_and_metadata_and_display_judgement():
    assert scope_name_or_none(IdentityScope.L3) == "L3"
    assert scope_name_or_none(" l3 ") == "L3"
    for bad in ("L9", "garbage", "", 3, None, ["L1"], True):
        assert scope_name_or_none(bad) is None, bad
    assert metadata_or_none(None) == {}
    assert metadata_or_none({"kind": "human"}) == {"kind": "human"}
    for bad in ("human", ["kind"], 123, {1: "x"}, {"k" * 200: 1}):
        assert metadata_or_none(bad) is None, bad
    assert display_name_or_none(" 贾维斯主人 ") == "贾维斯主人"
    assert display_name_or_none(None) == ""
    for bad in ("a\nb", "x" * 65, 123, ["x"]):
        assert display_name_or_none(bad) is None, bad


def test_create_identity_rejects_bad_body(manager):
    assert manager.create_identity("bob", permissions="readwrite") is None
    assert manager.create_identity("bob", permissions=["read", 1]) is None
    assert manager.create_identity("bob", scope="garbage") is None
    assert manager.create_identity("bob", scope=3) is None
    assert manager.create_identity("bob", metadata="human") is None
    assert manager.get_identity_by_principal("bob") is None
    ok = manager.create_identity(
        "bob", permissions={"read"}, scope="l2",
        metadata={"kind": "agent"})
    assert ok is not None and ok.scope is IdentityScope.L2
    assert ok.permissions == {"read"}
    # Substring is not a permission.
    assert manager.check_permission(ok.id, "rea") is False
    assert manager.check_permission(ok.id, "read", scope="L2") is True
    assert manager.check_permission(ok.id, ["read"]) is False
    assert manager.check_permission(ok.id, "read", scope="garbage") is False
    assert manager.check_permission(["x"], "read") is False
    assert manager.get_identity(["x"]) is None


def test_grant_revoke_judgement(manager):
    ident = manager.create_identity("carol", scope=IdentityScope.L2)
    assert manager.grant_permission(ident.id, ["admin"]) is False
    assert manager.grant_permission(ident.id, "") is False
    assert manager.grant_permission(ident.id, "a\nb") is False
    assert manager.grant_permission(ident.id, "read", scope="garbage") is False
    assert manager.grant_permission(ident.id, " read ", scope="L2") is True
    assert ident.permissions == {"read"}
    assert manager.revoke_permission(ident.id, ["read"]) is False
    assert manager.revoke_permission(ident.id, " read ") is True
    assert manager.list_identities(scope="garbage") == []
    assert manager.audit_trail(ident.id, scope="garbage") == []


def test_human_display_name_judgement(manager):
    assert manager.create_human_identity("dave", display_name="a\nb") is None
    assert manager.create_human_identity("dave", display_name=123) is None
    ok = manager.create_human_identity("dave", display_name=" Dave ")
    assert ok is not None
    assert ok.metadata["display_name"] == "Dave"


def test_legacy_identity_object_reads_do_not_crash():
    bad = AgentIdentity(id="x", principal="p", permissions="readwrite",
                        scope="garbage", status="active", metadata="human")
    assert bad.namespace == "agent"
    assert bad.fingerprint
    from src.gateway.identity import _grant_view, _identity_view
    view = _identity_view(bad, include_permissions=True)
    assert view["permissions"] == []
    assert view["permission_count"] == 0
    assert view["scope"] == "garbage"
    assert _grant_view(bad) == []


def test_decode_permissions_legacy_rows():
    assert _decode_permissions(123) == []
    assert _decode_permissions({"a": 1}) == []
    assert _decode_permissions(True) == []
    assert _decode_permissions(["read", 123, None, ["x"]]) == ["read"]
    assert _decode_permissions("read,write") == ["read", "write"]
    assert _decode_permissions('["read", 123]') == ["read"]


def test_normalize_account_record_no_char_permissions():
    rec = _normalize_account_record({
        "principal": "alice", "permissions": "readwrite",
        "allow_superior_key_use": "false", "status": "garbage"})
    assert rec["permissions"] == []
    assert rec["allow_superior_key_use"] is False
    rec2 = _normalize_account_record({
        "principal": "alice", "permissions": ["read", 123],
        "allow_superior_key_use": True})
    assert rec2["permissions"] == ["read"]
    assert rec2["allow_superior_key_use"] is True


def test_register_root_star_permission_and_honest_body_error(manager):
    # ci32-backup: seeds/backup bundles register root with {"*"};
    # that used to fail as a misleading ACCOUNT_EXISTS.
    from src.kernels.identity._accounts import AccountError

    with pytest.raises(AccountError) as excinfo:
        manager.register_root_account("root1", permissions={"a\nb"})
    assert excinfo.value.code == "ACCOUNT_PERMISSIONS_INVALID"
    node, _code = manager.register_root_account(
        "root1", permissions={"*"})
    assert node.principal == "root1"
    assert node.permissions == frozenset({"*"})
