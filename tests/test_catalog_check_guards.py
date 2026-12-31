"""Catalog shape judgement guards (catalog-check 20261226)."""
import pytest

from src.ai import model_router as routing
from src.common.catalog_value import (
    base_url_or_none,
    capabilities_or_none,
    enabled_or_false,
    label_or_none,
    principals_or_empty,
)
from src.gateway.ai_management import AIStateManager, GoalWorkError
from src.gateway import skill_library


def test_authority_shapes():
    assert label_or_none(" deepseek-chat ") == "deepseek-chat"
    assert label_or_none(["x"]) is None
    assert label_or_none("a\nb") is None
    assert label_or_none("x" * 201) is None
    assert enabled_or_false(True) is True
    assert enabled_or_false(1) is True
    assert enabled_or_false("false") is False
    assert enabled_or_false("true") is False
    assert enabled_or_false(0) is False
    # Bare string is one principal, never split into characters.
    assert principals_or_empty("alice") == {"alice"}
    assert principals_or_empty(["alice", 3, " alice "]) == {"alice"}
    assert principals_or_empty({"alice": 1}) == set()
    assert principals_or_empty(None) == set()
    assert capabilities_or_none("read") == ["read"]
    assert capabilities_or_none(["read", "read", " write "]) == [
        "read", "write"]
    assert capabilities_or_none(["read", 3]) is None
    assert capabilities_or_none(None) == []
    assert base_url_or_none(None) == ""
    assert base_url_or_none(" https://api.example.com/v1 ") == \
        "https://api.example.com/v1"
    assert base_url_or_none(["https://x"]) is None
    assert base_url_or_none("javascript:alert(1)") is None
    assert base_url_or_none("https://user:pass@api.example.com") is None


class _Store:
    def __init__(self, records):
        self._records = records
        self.seen = None

    def list_models(self, *, visible_to=None, allow_unowned=False):
        self.seen = (visible_to, allow_unowned)
        return self._records


_BASE = {"id": "m1", "provider": "deepseek", "model": "deepseek-chat",
         "enabled": True, "owner_principal": "alice"}


def test_model_catalog_shapes_fail_closed():
    store = _Store([
        dict(_BASE, enabled="false"),                 # disabled stays out
        dict(_BASE, id="m2", enabled=1),
        "garbage",                                     # bad row skipped
        dict(_BASE, id=["m3"]),                        # no repr id
        dict(_BASE, id="m4", provider=["deepseek"]),
        dict(_BASE, id="m5", model="a\nb"),
        dict(_BASE, id="m6", base_url=["https://x"]),
        dict(_BASE, id="m2", model="other",           # duplicate: first wins
             owner_principal="mallory"),
        dict(_BASE, id="m7", owner_principal=["alice"]),
    ])
    profiles = routing.catalog_from_store(store=store)
    assert list(profiles) == ["m2"]
    assert profiles["m2"].model_name == "deepseek-chat"
    # Non-list store output reads empty, never iterates keys/chars.
    assert routing.catalog_from_store(store=_Store({"m1": _BASE})) == {}
    assert routing.catalog_from_store(store=_Store("m1")) == {}


def test_model_catalog_owner_scope_not_split():
    # Bare allow_owners is one owner; "a" must not borrow via "alice".
    profiles = routing.catalog_from_store(
        store=_Store([_BASE]), allow_owners="alice")
    assert list(profiles) == ["m1"]
    profiles = routing.catalog_from_store(
        store=_Store([dict(_BASE, owner_principal="a")]),
        allow_owners="alice")
    assert profiles == {}
    # Garbage allow_owners authorises nobody.
    profiles = routing.catalog_from_store(
        store=_Store([_BASE]), allow_owners={"alice": 1})
    assert profiles == {}
    # visible_to / allow_unowned judged before the store sees them.
    store = _Store([_BASE])
    routing.catalog_from_store(
        store=store, visible_to="alice", allow_unowned="false")
    assert store.seen == (["alice"], False)


def test_capability_validate_and_cache_copy():
    mgr = object.__new__(AIStateManager)  # bypass SingletonMixin, fresh stub
    mgr._capability_catalog_cache = [{"id": "read"}, {"id": "write"}]
    assert mgr._validate_capabilities("read") == ["read"]
    assert mgr._validate_capabilities(["read", "read"]) == ["read"]
    with pytest.raises(GoalWorkError):
        mgr._validate_capabilities([1])
    with pytest.raises(GoalWorkError):
        mgr._validate_capabilities(["bogus"])
    # Callers cannot poison the cached catalog.
    out = mgr.capability_catalog()
    out.append({"id": "evil"})
    out[0]["id"] = "evil"
    assert [c["id"] for c in mgr.capability_catalog()] == ["read", "write"]


def test_capability_catalog_failure_not_cached(monkeypatch):
    import src.ai.tools_local as tools_local

    def boom():
        raise RuntimeError("registry down")

    monkeypatch.setattr(tools_local, "build_local_tool_registry", boom)
    mgr = object.__new__(AIStateManager)  # bypass SingletonMixin, fresh stub
    mgr._capability_catalog_cache = None
    assert mgr.capability_catalog() == []
    assert mgr._capability_catalog_cache is None


def test_skill_scan_catalog_shapes(tmp_path, monkeypatch):
    root = tmp_path / "catalog"
    (root / "good").mkdir(parents=True)
    (root / "bad").mkdir()
    monkeypatch.setenv("JARVIS_SKILL_CATALOG_DIR", str(root))

    import src.gateway.skill_packages as packages

    def fake_inspect(path):
        if path.endswith("bad"):
            return ["not", "a", "dict"]
        return {"name": ["repr"], "version": "1.0", "author": "a",
                "description": "d", "source_tier": "official",
                "category": "c", "has_scripts": "false",
                "entrypoints": "run.py"}

    monkeypatch.setattr(packages, "inspect_path", fake_inspect)
    rows = {r["path"].rsplit("/", 1)[-1]: r
            for r in skill_library.scan_catalog()}
    assert rows["good"]["name"] == ""
    assert rows["good"]["has_scripts"] is False
    assert rows["good"]["entrypoints"] == []
    assert rows["bad"]["error"]
