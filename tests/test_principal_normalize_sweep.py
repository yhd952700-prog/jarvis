"""Principal 归一扫查: 空白+human: 前缀的各种拼写必须同一主体.

缺口 (2026-12-26 扫查): normalize_principal 只剥行首 human:, 不剥空白.
" human:alice" 经各入口 normalize().strip() 后变成字面 principal
"human:alice" -- 与 alice 并存的影子账号, 且 " human:role:admin"
绕过 role: 保留名拒绝. 查找面 get_identity_by_principal/get_account
与 Space membership 面只 strip 不归一, 同一主体不同拼写互不可见.
"""
import pytest

from src.common.principal_names import is_reserved_role_principal
from src.company_space.store import CompanySpaceStore
from src.kernels.identity import get_identity_manager, normalize_principal


@pytest.fixture
def manager(tmp_path, monkeypatch):
    for name in ("AUDIT_DB_PATH", "JARVIS_HUMAN_IDENTITIES_FILE",
                 "JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("AUDIT_DB_PATH", str(tmp_path / "audit.sqlite3"))
    monkeypatch.setenv("JARVIS_HUMAN_IDENTITIES_FILE",
                       str(tmp_path / "humans.json"))
    monkeypatch.setenv("JARVIS_HUMAN_IDENTITIES_INTEGRITY_KEY", "k" * 64)
    return get_identity_manager()


@pytest.mark.parametrize("raw", [
    "alice", " alice ", "human:alice", " human:alice",
    "human: alice ", "human:human:alice", " human: human: alice ",
])
def test_normalize_principal_whitespace_canonical(raw):
    assert normalize_principal(raw) == "alice"
    assert normalize_principal(normalize_principal(raw)) == "alice"


def test_normalize_unmasks_reserved_role():
    assert normalize_principal(" human:role:admin") == "role:admin"
    assert is_reserved_role_principal(
        normalize_principal(" human:role:admin"))


def test_no_shadow_identity_via_whitespace_prefix(manager):
    first = manager.create_human_identity("alice")
    assert first is not None and first.id == "human:alice"
    assert manager.create_human_identity(" human:alice") is None
    assert manager.get_identity_by_principal("human:alice") is first
    assert manager.get_identity_by_principal(" alice ") is first


def test_account_lookup_and_role_reject_canonical(manager):
    node, _code = manager.register_root_account(" human:boss")
    assert node.principal == "boss"
    assert manager.get_account("human:boss") is node
    assert manager.get_account(" boss ") is node
    with pytest.raises(Exception):
        manager.create_member_account("boss", " human:role:admin")


def test_space_membership_principal_canonical(tmp_path):
    store = CompanySpaceStore(tmp_path / "cs.db")
    try:
        company = store.create_company("公司A", " human:alice")
        sid = company["space_id"]
        assert company["owner"] == "alice"
        assert store.get_membership(sid, "human:alice")["role"] == "owner"
        added = store.add_member(sid, " human:bob ", "member",
                                 actor="human:alice")
        assert added["principal_id"] == "bob"
        assert store.get_membership(sid, "human:bob") is not None
        assert store.list_memberships(" human:bob ")
        ctx = store.resolve_space_context(sid, " human:bob ")
        assert ctx.principal_id == "bob"
        with pytest.raises(ValueError):
            store.add_member(sid, " human:role:admin", "viewer",
                             actor="alice")
        assert store.remove_member(sid, "human:bob", actor="alice")
    finally:
        store.close()
