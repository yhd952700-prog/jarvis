"""Registry field judgement: TS sole authority (dual138 A)."""
from __future__ import annotations

import pytest

from src.dual_engine import registry_fields as contract
from src.workbench.store import (
    RegistryFieldError,
    validate_avatar_id,
    validate_memory_scope,
)


def test_contract_methods_and_envelope():
    assert frozenset({
        "avatar_id", "memory_scope",
    }) == contract.METHODS
    assert contract.envelope_space_id("") == "global_legacy"
    assert contract.envelope_space_id(" sp ") == "sp"


def test_avatar_id_ok_paths():
    assert validate_avatar_id(None) == ""
    assert validate_avatar_id("  ") == ""
    assert validate_avatar_id(" custom ") == "custom"
    assert validate_avatar_id("jarvis-family-01") == "jarvis-family-01"
    assert validate_avatar_id("jarvis-family-14") == "jarvis-family-14"
    assert validate_avatar_id(
        "jarvis-family-00", allow_chief=True) == "jarvis-family-00"
    # Non-string values coerce through str(value or "") as before.
    assert validate_avatar_id(0) == ""
    assert validate_avatar_id(False) == ""


def test_avatar_id_rejections():
    with pytest.raises(RegistryFieldError) as chief:
        validate_avatar_id("jarvis-family-00")
    assert chief.value.code == "invalid_avatar_id"
    with pytest.raises(RegistryFieldError, match="jarvis-family-15"):
        validate_avatar_id(" jarvis-family-15 ")
    with pytest.raises(RegistryFieldError, match="CUSTOM"):
        validate_avatar_id("CUSTOM")


def test_memory_scope_paths():
    assert validate_memory_scope(None) == "private"
    assert validate_memory_scope("  ") == "private"
    assert validate_memory_scope(" Private ") == "private"
    assert validate_memory_scope("DEPARTMENT") == "department"
    assert validate_memory_scope("global") == "global"
    with pytest.raises(RegistryFieldError) as bad:
        validate_memory_scope("everyone")
    assert bad.value.code == "invalid_memory_scope"


def test_conversion_errors_propagate():
    class Boom:
        def __bool__(self):
            raise RuntimeError("bool boom")

    with pytest.raises(RuntimeError, match="bool boom"):
        validate_avatar_id(Boom())
    with pytest.raises(RuntimeError, match="bool boom"):
        validate_memory_scope(Boom())
