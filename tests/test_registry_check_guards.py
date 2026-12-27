"""registry-check-b guards: version/migration registry shapes fail-closed."""
import pytest

from src.plugins.version_registry import VersionEntry, VersionRegistry
from src.providers.registry import get_provider, registry
from src.model_gateway.provider_normalization import UnknownProviderError
from src.upgrade.migration_registry import (
    MigrationEntry, MigrationGateError, MigrationKind,
    authorize_migration, pre_upgrade_requirements,
)


def test_version_entry_shape_judged():
    r = VersionRegistry()
    for bad in [(["x"], "1.0", "a"), ("x", ["1.0"], "a"), ("x", "1.0", ["a"]),
                ("", "1.0", "a"), ("x", "1.0", ""), ("  ", "1.0", "a")]:
        with pytest.raises(ValueError):
            r.register(*bad)
    with pytest.raises(ValueError):
        r.register("x", "1.0", "a", score=float("nan"))
    with pytest.raises(ValueError):
        r.register("x", "1.0", "a", score="false")
    with pytest.raises(ValueError):
        VersionEntry("x", "1.0", "a", created_at=float("inf"))
    assert r.active("x") is None


def test_version_semantic_duplicate_and_rollback_pointer():
    r = VersionRegistry()
    r.register("skill", "1.0", "a", score=0.8)
    with pytest.raises(ValueError):
        r.register("skill", "1.0.0", "b")
    r.register("skill", "2.0", "b")
    assert r.active("skill").version == "2.0"
    r.rollback("skill", "1.0")
    r.register("skill", "0.9", "c")
    assert r.active("skill").version == "1.0"
    r.register("skill", "3.0", "d")
    assert r.active("skill").version == "3.0"


def test_version_read_faces_garbage_no_crash():
    r = VersionRegistry()
    entry = r.register("skill", "1.0", "a")
    assert r.active(["skill"]) is None
    assert r.compare(["skill"]) == []
    with pytest.raises(ValueError):
        r.rollback("skill", ["1.0"])
    entry.version = ["bad"]
    entry.score = "false"
    assert r.compare("skill") == []
    assert r.active("skill") is None
    r.register("skill", "2.0", "b")
    assert r.active("skill").version == "2.0"


def test_migration_entry_shape_judged():
    base = dict(migration_id="m", kind=MigrationKind.SCHEMA,
                from_version="1.0", to_version="2.0", summary="s")
    for over in [dict(migration_id=["m"]), dict(kind="banana"),
                 dict(from_version=["1"]), dict(summary=["s"]),
                 dict(destructive="false"), dict(reversible="false"),
                 dict(wipe_rebuild="false"), dict(forward_fix=["x"]),
                 dict(from_version="2.0", to_version="1.0"),
                 dict(from_version="banana")]:
        with pytest.raises(MigrationGateError):
            MigrationEntry(**{**base, **over}).validate()
    # kind string value normalizes to the enum
    e = MigrationEntry(**{**base, "kind": "schema"})
    e.validate()
    assert e.kind is MigrationKind.SCHEMA


def test_migration_gate_garbage_no_crash():
    with pytest.raises(MigrationGateError):
        authorize_migration(["x"])
    with pytest.raises(MigrationGateError):
        authorize_migration("credential-dpapi-wrap", authorization=["yes"])
    with pytest.raises(MigrationGateError):
        authorize_migration("credential-dpapi-wrap", authorization="   ")
    with pytest.raises(MigrationGateError):
        pre_upgrade_requirements(["x"])
    with pytest.raises(MigrationGateError):
        pre_upgrade_requirements("nope")
    assert authorize_migration(
        "credential-dpapi-wrap", authorization="hughes-20261226").destructive


def test_provider_registry_fail_closed_and_copy():
    for bad in [["mock"], None, "", "banana"]:
        with pytest.raises(UnknownProviderError):
            get_provider(bad)
    mapping = registry()
    mapping["mock"] = object
    assert registry()["mock"] is not object
