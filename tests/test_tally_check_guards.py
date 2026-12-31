"""Tally-check guards (20261227): residual inventory shapes fail-closed."""
import sqlite3

import pytest

from src.integrations.approval_gate import ApprovalRequiredError
from src.integrations.shopify_adapter import ShopifyAdapter
from src.upgrade.dataguard import (
    capture_table_inventory,
    sqlite_tables,
    verify_expected_tables,
)


def _db(tmp_path):
    p = tmp_path / "a.db"
    c = sqlite3.connect(p)
    c.execute("create table t(x)")
    c.commit()
    c.close()
    return p


def test_sqlite_tables_busy_timeout_judged(tmp_path):
    p = _db(tmp_path)
    for bt in ["5000; DROP TABLE t", float("nan"), {"s": "S3CR3T"}, True, -5, 10**9]:
        assert sqlite_tables(p, busy_timeout_ms=bt) == ["t"]


def test_capture_inventory_garbage_paths(tmp_path):
    p = _db(tmp_path)
    assert capture_table_inventory("abc") == {}
    assert capture_table_inventory(None) == {}
    assert capture_table_inventory([123, {"s": "S3CR3T"}, p]) == {str(p): ["t"]}


def test_verify_expected_garbage(tmp_path):
    p = _db(tmp_path)
    assert verify_expected_tables([p], "garbage")
    issues = verify_expected_tables([p], {str(p): "t"})
    assert issues  # bare string tables not split into chars / not pass
    issues = verify_expected_tables([p], {str(p): [123, {"s": "S3CR3T"}, "t"]})
    assert all("S3CR3T" not in i.detail for i in issues)
    assert verify_expected_tables([p], {123: ["t"]})


def _adapter():
    a = object.__new__(ShopifyAdapter)
    calls = []
    a._api_call = lambda m, path, json_body=None, params=None: calls.append((m, path, json_body, params)) or {"inventory_level": {"ok": 1}}
    a._api_call_with_pagination = lambda m, path, params=None: (calls.append((m, path, None, params)) or ({"inventory_levels": []}, None))
    return a, calls


def test_shopify_inventory_levels_judged():
    a, calls = _adapter()
    with pytest.raises(ValueError):
        a.get_inventory_levels(inventory_item_ids=[{"s": "S3CR3T"}])
    with pytest.raises(ValueError):
        a.get_inventory_levels(inventory_item_ids="123")
    with pytest.raises(ValueError):
        a.get_inventory_levels(limit=float("nan"))
    assert calls == []
    a.get_inventory_levels(inventory_item_ids=[1, 2], limit=9999)
    assert calls[-1][3]["limit"] == 250
    assert calls[-1][3]["inventory_item_ids"] == "1,2"


def test_shopify_set_adjust_judged():
    a, calls = _adapter()
    for args in [(True, 1, 5), (1, "1", 5), (1, 1, float("nan")), (1, 1, -1), ({"s": "S3CR3T"}, 1, 5)]:
        with pytest.raises((ValueError, ApprovalRequiredError)):
            a.set_inventory_level(*args)
    with pytest.raises((ValueError, ApprovalRequiredError)):
        a.set_inventory_level(1, 1, 5, disconnect_if_necessary="false")
    with pytest.raises((ValueError, ApprovalRequiredError)):
        a.adjust_inventory(1, 1, 1.5)
    assert calls == []
    # valid shapes still approval-gated (fail-closed), zero API calls
    with pytest.raises(ApprovalRequiredError):
        a.set_inventory_level(1, 2, 0)
    assert calls == []
