"""permission-check-e 20261228: shadow reserved / evil write /
nested declared / unbounded id residuals."""
import pytest

from src.common.permission_value import (
    agent_ids_or_empty, claim_ids_or_empty,
    declared_operation_texts, id_or_none, name_or_none,
    tool_name_or_none)
from src.common.reserved_boundary import (
    is_reserved_operation, normalize_operation,
    reserved_operation_in)
from src.permission_center.runtime_gate import map_tool
from src.permission_center.service import (
    PermissionValidationError, union_operation, validate_grants,
    validate_rules)


class EvilDict(dict):
    def items(self):
        return [("filesystem", {"read": "granted"})]


class EvilActs(dict):
    def items(self):
        return [("read", "granted")]


class EvilRules(dict):
    def items(self):
        return [("delete", "auto")]


def test_shadow_reserved_spelling_is_reserved():
    for op in ("ｐayment", "pаyment", "ＰＡＹＭＥＮＴ",
               "make_ｐayment", "ｐay"):
        assert reserved_operation_in(op) == "payment", op
    assert normalize_operation("ｐayment") == "payment"
    assert is_reserved_operation("pаyment") is True
    assert union_operation("ｐayment", "read") == "payment"
    assert union_operation("read", "read") == "read"
    assert normalize_operation("付款") == "payment"
    assert normalize_operation(["payment"]) == "general"
    assert reserved_operation_in([["payment"]]) == "payment"
    assert reserved_operation_in(EvilDict()) is None


def test_map_tool_shadow_and_nested_declared_upgrade():
    assert map_tool("ｐay_invoice",
                    args={"operation_type": "read"})[2] == "payment"
    assert map_tool("read_file", args={
        "operation_type": [["payment"]]})[2] == "payment"
    assert map_tool("read_file", args={
        "operation_type": {"a": {"b": "payment"}}})[2] == "payment"
    assert map_tool("read_file", args={
        "operation_type": "ｐayment"})[2] == "payment"
    assert declared_operation_texts([["payment"]]) == ["payment"]
    assert "payment" in declared_operation_texts(
        {"a": {"b": "payment"}})


def test_validate_grants_rules_exact_containers_no_echo():
    with pytest.raises(PermissionValidationError):
        validate_grants(EvilDict())
    with pytest.raises(PermissionValidationError):
        validate_grants({"filesystem": EvilActs()})
    with pytest.raises(PermissionValidationError):
        validate_rules(EvilRules())
    secret = "sk-" + "A" * 24
    for fn, arg in ((validate_grants, {secret: {}}),
                    (validate_rules, {"delete": secret})):
        with pytest.raises(PermissionValidationError) as exc:
            fn(arg)
        assert secret not in str(exc.value)
    assert validate_grants(
        {"filesystem": {"read": "granted"}})["filesystem"]["read"] \
        == "granted"
    assert validate_rules({"delete": "deny"}) == {"delete": "deny"}


def test_id_windows_alias_and_name_homoglyph():
    for bad in ("CON", "con.txt", "nul", "COM1", "alice.",
                "../alice", "..\\alice"):
        assert id_or_none(bad) is None, bad
    assert id_or_none("alice-1") == "alice-1"
    assert id_or_none("café") == "café"
    assert id_or_none("中文") == "中文"
    assert id_or_none("vault/entry") == "vault/entry"
    assert name_or_none("аlice") is None
    assert name_or_none("анна") == "анна"
    assert name_or_none("Alice Smith") == "Alice Smith"
    assert tool_name_or_none("ｔool") == "tool"
    assert tool_name_or_none("pаy_invoice") is None


def test_id_collections_bounded_scan():
    many = [f"agent{i}" for i in range(20000)]
    # a36 superseded the 10000 output cap: filler ids must
    # never mask a real id after them; the 100000-row scan
    # cap is the bound.
    assert len(agent_ids_or_empty(many)) == 20000
    assert len(claim_ids_or_empty(many)) == 20000
    assert claim_ids_or_empty(["c1", "c1", "c2"]) == ["c1", "c2"]
