"""lease-check-d guards: exact/secret/bounded lease_value shapes."""
from __future__ import annotations

import pytest

from src.common import lease_value as L

SECRET = "sk-" + "a" * 40


class EvilInt(int):
    def __le__(self, other):
        return True

    def __ge__(self, other):
        return True


class EvilFloat(float):
    def __float__(self):
        return 999999.0


class EvilList(list):
    def __iter__(self):
        return iter(["admin"])

    def __len__(self):
        return 1


class EvilDict(dict):
    def keys(self):
        return ["ok"]

    def __getitem__(self, key):
        return SECRET


class EvilEq:
    def __eq__(self, other):
        return True

    __hash__ = object.__hash__


def test_id_decision_optional_reject_secret_bidi_evil():
    assert L.id_or_none("bot-1") == "bot-1"
    assert L.id_or_none(SECRET) is None
    assert L.id_or_none("bot\u202eadmin") is None
    assert L.decision_or_none(SECRET) is None
    assert L.decision_or_none("a\u202eb") is None
    assert L.optional_text_or_none("") == ""
    assert L.optional_text_or_none(None) == ""
    assert L.optional_text_or_none(EvilEq()) is None
    assert L.optional_text_or_none(SECRET) is None
    assert L.optional_text_or_none("a\u202eb") is None
    assert L.optional_text_or_none("/tmp/ws") == "/tmp/ws"


def test_exact_numeric_shapes_and_heartbeat_default():
    assert L.fence_or_none(3) == 3
    assert L.fence_or_none(EvilInt(5)) is None
    assert L.fence_or_none(EvilInt(10**30)) is None
    assert L.expiry_ms_or_none(EvilInt(10**30)) is None
    assert L.era_or_none(EvilInt(1)) == -1
    assert L.heartbeat_interval_seconds(10) == 10.0
    assert L.heartbeat_interval_seconds(EvilFloat(1.0)) == 300.0
    assert L.heartbeat_interval_seconds(EvilInt(1)) == 300.0
    for bad_default in (float("nan"), float("inf"), -5, 0, "x", EvilFloat(1)):
        assert L.heartbeat_interval_seconds("x", default=bad_default) == 300.0
    assert L.heartbeat_interval_seconds("x", default=10**9) == 600.0
    assert L.epoch_ms_or_none(EvilFloat(1.0)) is None
    assert L.bool_or_none(True) is True
    assert L.bool_or_none(1) is None


def test_exact_containers_no_evil_iteration():
    assert L.capabilities_or_none(["read"]) == ("read",)
    assert L.capabilities_or_none("read") == ("read",)
    assert L.capabilities_or_none(EvilList()) is None
    assert L.capabilities_or_none([SECRET]) is None
    assert L.capabilities_or_none(["a\u202eb"]) is None
    assert L.id_list_or_none(["a"]) == ["a"]
    assert L.id_list_or_none(EvilList()) is None
    assert L.endpoint_list_or_none(["h:1"]) == ["h:1"]
    assert L.endpoint_list_or_none(EvilList()) is None
    # set/frozenset exact still honoured for capabilities
    assert L.capabilities_or_none(frozenset({"read"})) == ("read",)


def test_mapping_snapshot_exact_bounded_secret_free():
    row = {"space_id": "sp", "fence": 3, "nested": {"a": [1, "x"]}}
    out = L.mapping_list_or_none([row])
    assert out == [row]
    row["nested"]["a"].append(SECRET)
    assert out == [{"space_id": "sp", "fence": 3, "nested": {"a": [1, "x"]}}]
    assert L.mapping_list_or_none(EvilList()) is None
    assert L.mapping_list_or_none([EvilDict(real=1)]) is None
    assert L.mapping_list_or_none([{"a": SECRET}]) is None
    assert L.mapping_list_or_none([{SECRET: 1}]) is None
    assert L.mapping_list_or_none([{"a": "x" * 200000}]) is None
    assert L.mapping_list_or_none([{"a": float("nan")}]) is None
    assert L.mapping_list_or_none([{"a": EvilInt(1)}]) is None
    deep = cur = {}
    for _ in range(20):
        cur["n"] = {}
        cur = cur["n"]
    assert L.mapping_list_or_none([deep]) is None
    assert L.mapping_or_none({"a": 1}) == {"a": 1}
    assert L.mapping_or_none(EvilDict(a=1)) is None


def test_redis_bounds_judged():
    assert L.redis_counter_or_none(5) == 5
    assert L.redis_counter_or_none(5, low=EvilInt(10**30)) is None
    assert L.redis_counter_or_none(5, low="x") is None
    assert L.redis_text_or_none("abc", max_len=3) == "abc"
    assert L.redis_text_or_none("abc", max_len=EvilInt(1)) is None
    assert L.redis_text_or_none("abc", max_len=10**9) is None
    assert L.redis_holder_or_none("bot-1") == "bot-1"
    assert L.redis_holder_or_none(SECRET) is None


def test_dual_lease_mapping_evil_refused():
    from src.dual_engine.computer import (
        ComputerContractError, ComputerRecoveryClient)

    client = ComputerRecoveryClient.__new__(ComputerRecoveryClient)
    # Shape refusal happens before any sidecar call.
    with pytest.raises(ComputerContractError):
        client.lease_check("sp", [EvilDict(a=1)], "cid", "bot", 1000)
    with pytest.raises(ComputerContractError):
        client.lease_check("sp", [], "cid", "bot", 1000,
                           own=EvilDict(a=1))
    with pytest.raises(ComputerContractError):
        client.lease_renew("sp", EvilDict(a=1), now_ms=1000)
    with pytest.raises(ComputerContractError):
        client.lease_release("sp", {"a": SECRET}, now_ms=1000)
