"""principal-check 2026-12-26: principal/actor/subject judgement."""
import pytest

from src.common.principal_names import (
    normalize_principal, principal_or_none, principals_or_empty)
from src.company_space.store import CompanySpaceStore
from src.kernels.identity import get_identity_manager
from src.spaces.store import SpaceStore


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


def test_normalize_non_string_never_repr_principal():
    assert normalize_principal(["alice"]) == ""
    assert normalize_principal(True) == ""
    assert normalize_principal(123) == ""
    assert normalize_principal(None) == ""


def test_normalize_nfc_one_principal():
    assert normalize_principal("cafe\u0301") == "caf\u00e9"
    assert normalize_principal("human:cafe\u0301") == "caf\u00e9"


def test_principal_or_none_strict():
    assert principal_or_none(" human:alice ") == "alice"
    for bad in (["alice"], True, 123, "", "human:", "role:admin",
                " human:role:admin", "a\nb", "a\x00b", "a\u202eb",
                "x" * 129, "a\ud800b"):
        assert principal_or_none(bad) is None, bad
    assert principal_or_none("x" * 128) == "x" * 128


def test_principals_or_empty_bare_string_not_chars():
    assert principals_or_empty("alice") == {"alice"}
    entries = ["alice", "human:bob", ["x"], "role:a", "a\nb", ""]
    assert principals_or_empty(entries) == {"alice", "bob"}
    assert principals_or_empty(None) == set()
    assert principals_or_empty(123) == set()


def test_identity_create_rejects_bad_principal(manager):
    for bad in ("a\nb", "x" * 129, "role:admin", "a\u202eb"):
        assert manager.create_human_identity(bad) is None, bad
    first = manager.create_human_identity("cafe\u0301")
    assert first is not None and first.principal == "caf\u00e9"
    assert manager.create_human_identity("caf\u00e9") is None
    with pytest.raises(Exception):
        manager.register_root_account("a\nb")


def test_company_add_member_rejects_bad_principal(tmp_path):
    store = CompanySpaceStore(tmp_path / "cs.db")
    try:
        sid = store.create_company("公司A", "alice")["space_id"]
        for bad in (["bob"], "b\nob", "x" * 129, True):
            with pytest.raises(ValueError):
                store.add_member(sid, bad, "member", actor="alice")
    finally:
        store.close()


def test_legacy_space_owner_and_member_judgement(tmp_path):
    store = SpaceStore(str(tmp_path / "s.db"))
    with pytest.raises(ValueError):
        store.create_space("", "orphan")
    with pytest.raises(ValueError):
        store.create_space("role:admin", "x")
    with pytest.raises(ValueError):
        store.create_space(["alice"], "x")
    sp = store.create_space("alice", "y")
    with pytest.raises(ValueError):
        store.add_member(sp["space_id"], "role:owner", "admin")
    # bare-string principals is one principal, not its characters
    assert store.get_space(sp["space_id"], principals="alice") is not None
    assert store.get_space(sp["space_id"], principals="a") is None
    assert [s["name"] for s in store.list_spaces("alice")] == ["y"]
    assert store.list_spaces("a") == []
