"""Catalog write-surface guards (catalog-check-b 20261226).

Registration: docs/CATALOG-CHECK-B-20261226.md
"""
import pytest

from src.ai.model_config import ModelConfigError, ModelConfigStore
from src.common.catalog_value import (
    flag_or_none,
    preset_row_or_none,
    timeout_or_none,
)
from src.model_hub.store import ModelHubStore


def _store(tmp_path):
    return ModelConfigStore(db_path=str(tmp_path / "mc.db"),
                            key_path=str(tmp_path / "mc.key"))


def _payload(**over):
    p = {"name": "n1", "provider": "mock", "model": "m1", "timeout": 30}
    p.update(over)
    return p


def test_authority_write_shapes():
    assert flag_or_none(True) is True
    assert flag_or_none(False) is False
    assert flag_or_none(1) is True
    assert flag_or_none(0) is False
    assert flag_or_none("false") is None
    assert flag_or_none("true") is None
    assert flag_or_none(None) is None
    assert timeout_or_none(30) == 30.0
    assert timeout_or_none(True) is None
    assert timeout_or_none("30") is None
    assert timeout_or_none(float("nan")) is None
    assert timeout_or_none(0) is None
    assert timeout_or_none(601) is None
    good = preset_row_or_none({"id": "acme", "label": "Acme",
                               "base_url": "https://api.acme.example/v1",
                               "model": "acme-1", "hint": "hi"})
    assert good["id"] == "acme"
    assert preset_row_or_none({"id": ["x"], "label": "A",
                               "base_url": "https://a.example"}) is None
    assert preset_row_or_none({"id": "x", "label": "A",
                               "base_url": "javascript:alert(1)"}) is None
    assert preset_row_or_none({"id": "x", "label": "A",
                               "base_url": "https://u:p@a.example"}) is None
    row = preset_row_or_none({"id": "x", "label": "A",
                              "base_url": "https://a.example",
                              "model": ["m"], "hint": 123})
    assert row["model"] == "" and row["hint"] == ""


def test_create_write_shapes_rejected(tmp_path):
    s = _store(tmp_path)
    for over in ({"enabled": "false"}, {"is_default": "false"},
                 {"name": ["evil"]}, {"model": ["evil"]},
                 {"name": "a\nb"}, {"model": "x" * 129},
                 {"base_url": "https://user:pass@api.example.com/v1"},
                 {"base_url": "https://"},
                 {"base_url": "https://api.example.com/v1 x"},
                 {"timeout": True}, {"timeout": "30"},
                 {"owner_principal": ["alice"]},
                 {"owner_principal": "a\nb"},
                 {"provider": ["mock"]}):
        with pytest.raises(ModelConfigError):
            s.create(_payload(**over), "admin")
    assert s.list_models() == []
    created = s.create(_payload(enabled=False), "admin")
    assert created["enabled"] is False


def test_update_write_shapes_rejected_not_crash(tmp_path):
    s = _store(tmp_path)
    created = s.create(_payload(), "admin")
    for patch in ({"enabled": "false"}, {"name": ["evil"]},
                  {"model": ["evil"]}, {"is_default": "false"},
                  {"owner_principal": ["alice"]},
                  {"base_url": "https://user:pass@api.example.com"},
                  {"timeout": True}):
        with pytest.raises(ModelConfigError):
            s.update(created["id"], patch, "admin")
    after = s.get_public(created["id"])
    assert after["name"] == "n1" and after["enabled"] is True
    updated = s.update(created["id"], {"enabled": False}, "admin")
    assert updated["enabled"] is False


def test_hub_preset_and_bool_writes_fail_closed():
    h = ModelHubStore(":memory:")
    with pytest.raises(ValueError):
        h.insert_custom_preset({"id": ["evil"], "label": ["x"],
                                "base_url": "javascript:alert(1)"})
    h.insert_custom_preset({"id": "acme", "label": "Acme",
                            "base_url": "https://api.acme.example/v1",
                            "model": "acme-1", "hint": "hi"})
    # Stored bad row (direct SQL, legacy shape) is skipped on read,
    # never crashes the preset payload.
    h._conn.execute(
        "INSERT INTO custom_vendor_presets VALUES (?,?,?,?,?,?)",
        ("bad", None, "javascript:alert(1)", None, None, "t"))
    h._conn.commit()
    rows = h.list_custom_presets()
    assert [r["id"] for r in rows] == ["acme"]
    h.insert_provider({"provider_id": "p1", "display_name": "P",
                       "adapter_type": "openai", "protocol": "openai",
                       "auth_kind": "api_key", "is_mock": "false",
                       "created_at": "t", "updated_at": "t"})
    assert h.get_provider("p1")["is_mock"] in (0, False)
    h.insert_model({"model_pk": "mp1", "provider_id": "p1",
                    "upstream_model_id": "m", "display_name": "d",
                    "enabled": "false", "created_at": "t",
                    "updated_at": "t"})
    assert h.get_model("mp1")["enabled"] in (0, False)
    h.update_model("mp1", {"enabled": "false"})
    assert h.get_model("mp1")["enabled"] in (0, False)
