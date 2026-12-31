"""chain-check 20261226 guard: hash/delegation chain shape fail-closed."""
import hashlib

import pytest

from src.common.hash_chain import (
    HashChainStoreMixin, compute_hash, verify_by_canon_version,
    verify_declared_hash,
)

DIGEST = hashlib.sha256(b"x").hexdigest()


def test_alg_and_version_containers_fail_closed_not_crash():
    with pytest.raises(ValueError):
        compute_hash(["sha256"], b"x")
    assert verify_declared_hash(["sha256"], b"x", DIGEST) == (False, "unknown")
    assert verify_declared_hash({"a": 1}, b"x", DIGEST) == (False, "unknown")
    assert verify_by_canon_version(["CURRENT"], b"x", DIGEST, "sha256") == (
        False, "unknown_version")
    assert verify_by_canon_version("CURRENT", b"x", DIGEST, ["sha256"]) == (
        False, "unknown")
    assert verify_by_canon_version("CURRENT", b"x", DIGEST, "sha256") == (
        True, "ok")


def test_data_and_expected_shapes():
    with pytest.raises(ValueError):
        compute_hash("sha256", "x")
    with pytest.raises(ValueError):
        compute_hash("sha256", None)
    assert verify_declared_hash("sha256", "x", DIGEST) == (False, "mismatch")
    assert verify_declared_hash("sha256", b"x", [DIGEST]) == (False, "mismatch")
    assert verify_declared_hash("sha256", b"x", DIGEST.upper()) == (
        False, "mismatch")
    assert compute_hash("sha256", b"x") == DIGEST
    # bytearray is bytes-like data, same digest
    assert compute_hash("sha256", bytearray(b"x")) == DIGEST


class _Rec:
    def __init__(self, d):
        self.d = d

    def to_dict(self):
        return self.d


class _Store(HashChainStoreMixin):
    _hash_chain_records_attr = "records"

    def __init__(self, records, alg="sha256", chain=None):
        self.records = records
        self._hash_alg = alg
        self._hash_chain = chain

    def _save(self):
        pass


def test_mixin_garbage_records_and_chain_verify_false():
    assert _Store([_Rec({})], chain=["0" * 64]).verify_integrity() is False
    assert _Store("ab", chain=["0" * 64, "1" * 64]).verify_integrity() is False
    assert _Store({"a": _Rec({"x": 1})}, chain="x").verify_integrity() is False
    assert _Store({"a": _Rec({"x": 1})}, alg=["sha256"],
                  chain=["0" * 64]).verify_integrity() is False
    assert _Store({"a": object()}, chain=["0" * 64]).verify_integrity() is False
    assert _Store({"a": _Rec([1])}, chain=["0" * 64]).verify_integrity() is False
    assert _Store({"a": _Rec({"x": float("nan")})},
                  chain=["0" * 64]).verify_integrity() is False
    assert _Store({"a": _Rec({"x": 1})},
                  chain=[{"token": "t"}]).verify_integrity() is False


def test_mixin_build_rejects_garbage_and_roundtrips():
    for bad in (_Store([_Rec({})]), _Store({"a": _Rec([1])}),
                _Store({"a": _Rec({"x": float("inf")})}),
                _Store({"a": object()}),
                _Store({"a": _Rec({"x": 1})}, alg=["sha256"])):
        with pytest.raises(ValueError):
            bad._build_hash_chain(persist=False)
    good = _Store({"b": _Rec({"x": 2}), "a": _Rec({"x": 1})})
    good._build_hash_chain(persist=False)
    assert len(good._hash_chain) == 2
    assert good.verify_integrity() is True
    good._hash_chain[0] = "0" * 64
    assert good.verify_integrity() is False


def test_delegation_chain_shapes():
    from src.ai.delegation_registry import (
        DelegationRegistry, current_chain, run_with_chain,
    )
    reg = DelegationRegistry()
    assert reg.set_spawn_paused("false") is False
    assert reg.is_spawn_paused() is False
    assert reg.set_spawn_paused(True) is True
    assert reg.set_spawn_paused(False) is False
    # bare string is one id, not char-split chain
    assert run_with_chain("bot-a", current_chain) == ("bot-a",)
    assert run_with_chain(["bot-a", {"x": 1}, "", " bot-b "],
                          current_chain) == ("bot-a", "bot-b")
    assert run_with_chain(None, current_chain) == ()
    assert current_chain() == ()


def test_delegation_register_container_ids_not_repr(monkeypatch):
    import src.ai.delegation_registry as dr

    monkeypatch.setattr(dr, "_register_verdict", lambda facts: {
        "decision": "accept", "reason": None,
        "space_source": "declared",
        "depth": facts["chain_length"] + 1})
    reg = dr.DelegationRegistry()
    # 容器 id 绝不 repr 进记录；缺归属 fail-closed 拒绝登记。
    with pytest.raises(dr.DelegationRejected):
        reg.register(parent_agent_id={"token": "t"}, child_agent_id=["c"],
                     space_id={"s": 1}, goal={"g": 1}, task_id=["t"],
                     chain="root")
    assert reg.list_recent() == []
    rec2 = reg.register(parent_agent_id=" p ", child_agent_id="c",
                        space_id="s1", goal="g", task_id="t1",
                        chain=["root", {"x": 1}])
    assert (rec2.parent_agent_id, rec2.chain) == ("p", ("root", "p", "c"))
    done = reg.finish(rec2.delegation_id, status="banana", error={"e": 1})
    assert done.status == "failed" and done.error == ""
