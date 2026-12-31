"""Anchor-check-b guard: residual audit-anchor shapes fail closed.

Probes before fix: a stored quorum bundle with threshold=0 verified
True with zero members; prove_inclusion built proofs over all leaves
so an older published root never verified after later appends;
negative root indices wrapped; a forged prev_entry (digest field
copied, never signed/recomputed) passed transparency linkage;
container roots were signed into the log; garbage receipts/records
crashed verify/from_record or rode repr into records.
"""
from __future__ import annotations

import hashlib
import json

import pytest

from src.kernels.audit.dual_signature import DEFAULT_SIGN_ALG, SIGN_ALGORITHMS
from src.kernels.audit.external_anchor import (
    ExternalAnchorReceipt,
    ExternalTransparencyAnchor,
    LocalReferenceLog,
    SignedTreeHead,
    verify_inclusion_proof,
)
from src.kernels.audit.inclusion_proof import (
    ChainHeadNotary,
    InclusionProof,
    PublishedRoot,
)
from src.kernels.audit.transparency_anchor import (
    AnchorLogEntry,
    AnchorReceipt,
    TransparencyAnchorLog,
)
from src.kernels.audit.trusted_timestamp import (
    QuorumTimestampAuthority,
    TimestampToken,
    TimestampTokenBundle,
)


class _FakeMember:
    def __init__(self, cid):
        self.cert_id = cid

    def verify_token(self, token, data):
        return False, "no"


def _quorum():
    q = QuorumTimestampAuthority.__new__(QuorumTimestampAuthority)
    q._members = [_FakeMember("a"), _FakeMember("b")]
    q._quorum = 2
    return q


def test_quorum_threshold_tamper_never_verifies():
    q = _quorum()
    ok, _ = q.verify_bundle(TimestampTokenBundle(0, 2, []), b"x")
    assert not ok
    ok, _ = q.verify_bundle(
        TimestampTokenBundle(1, 2, [{"tsa_token": "AA==",
                                     "tsa_cert_id": "a"}]), b"x")
    assert not ok
    ok, _ = q.verify_bundle(TimestampTokenBundle(True, 2, []), b"x")
    assert not ok
    ok, _ = q.verify_bundle(
        TimestampTokenBundle(2, 2, ["garbage", {"tsa_cert_id": []}]), b"x")
    assert not ok
    with pytest.raises(ValueError):
        TimestampTokenBundle.from_record(
            {"threshold": "1", "members": True, "tokens": "abc"})
    with pytest.raises(ValueError):
        TimestampTokenBundle.from_record(
            {"threshold": 1, "members": 1,
             "tokens": [{"tsa_token": "AA==", "tsa_cert_id": "a",
                         "secret": "ride"}]})


def test_inclusion_old_root_proof_and_index_shapes():
    n = ChainHeadNotary()
    for i in range(2):
        n.append_head(hashlib.sha256(bytes([i])).digest())
    n.publish_root()
    for i in range(2, 6):
        n.append_head(hashlib.sha256(bytes([i])).digest())
    proof = n.prove_inclusion(0, root_index=0)
    ok, reason = n.verify_inclusion(hashlib.sha256(bytes([0])).digest(),
                                    proof)
    assert ok, reason
    with pytest.raises((IndexError, ValueError)):
        n.published_root(-1)
    with pytest.raises((IndexError, ValueError)):
        n.prove_inclusion(0, root_index=-1)
    with pytest.raises((IndexError, ValueError)):
        n.prove_inclusion(True)
    with pytest.raises(ValueError):
        ChainHeadNotary(True)
    with pytest.raises(ValueError):
        ChainHeadNotary("64")
    with pytest.raises(ValueError):
        InclusionProof.from_record(
            {"leaf_index": "0", "siblings": "abcd", "root": "00" * 32})
    with pytest.raises(ValueError):
        PublishedRoot.from_record(
            {"root_index": True, "leaf_count": 1.9,
             "root_hash": {"k": "secret"}, "provenance": "x"})
    n2 = ChainHeadNotary()
    n2._leaves = [hashlib.sha256(b"a").digest()]
    n2._roots = [PublishedRoot(0, 0, "00" * 32)]
    ok, _ = n2.verify_self_consistency()
    assert not ok
    ok, _ = n.verify_inclusion(b"leaf", {"garbage": 1})
    assert not ok


def test_external_anchor_garbage_fails_closed():
    ok, _ = verify_inclusion_proof("leaf", True, "proof", "2", "root")
    assert not ok
    with pytest.raises(ValueError):
        ExternalAnchorReceipt.from_record({
            "index": "0", "proof": "abcd", "self_attested": "false",
            "sth": {"tree_size": "1", "root_hash": {"k": 1},
                    "timestamp": [], "sig_alg": {}, "key_id": [],
                    "signature": {}}})
    ok, _ = SignedTreeHead(1, "00" * 32, "t", {}, "k", "AA==").verify(b"pub")
    assert not ok
    priv, pub = SIGN_ALGORITHMS[DEFAULT_SIGN_ALG].generate_keypair()
    log = LocalReferenceLog(log_priv=priv, log_pub=pub)
    anchor = ExternalTransparencyAnchor(
        external_pub_pem=pub, transport=log, self_attested=True)
    with pytest.raises(ValueError):
        anchor.publish({"k": "secret"})
    with pytest.raises(ValueError):
        anchor.publish("")
    assert anchor.anchored_roots == []
    ok, _ = anchor.verify_receipt({"garbage": 1}, "ab" * 32)
    assert not ok
    receipt = anchor.publish("ab" * 32)
    receipt.proof = ["zz"]
    ok, _ = anchor.verify_receipt(receipt, "ab" * 32)
    assert not ok


def test_transparency_forged_predecessor_and_garbage():
    log = TransparencyAnchorLog()
    log.publish("ab" * 32)
    rec2 = log.publish("cd" * 32)
    forged = AnchorReceipt(
        entry=rec2.entry,
        prev_entry=AnchorLogEntry(
            seq=99, prev="x", notary_root_hash="zz", gen_time="t",
            sig_alg="x", key_id="y", signature="AA==",
            digest=rec2.entry.prev))
    ok, _ = log.verify_receipt(forged)
    assert not ok
    with pytest.raises(ValueError):
        log.publish({"k": "secret"})
    with pytest.raises(ValueError):
        TransparencyAnchorLog().publish("")
    ok, _ = log.verify_receipt({"garbage": 1})
    assert not ok
    with pytest.raises(ValueError):
        AnchorLogEntry.from_record({
            "seq": True, "prev": [], "notary_root_hash": {},
            "gen_time": 1, "sig_alg": [], "key_id": {},
            "signature": [], "digest": {"k": "secret"}})


def test_timestamp_token_and_quorum_shapes():
    with pytest.raises(ValueError):
        TimestampToken("abc", "now", {"k": "secret"})
    bundle = TimestampTokenBundle(1, 1, [{"tsa_gen_time": {"x": 1}}])
    assert bundle.gen_time is None
    assert bundle.token_b64 is None
    with pytest.raises(ValueError):
        QuorumTimestampAuthority("ab", True)
    with pytest.raises(ValueError):
        QuorumTimestampAuthority([_FakeMember("a")], True)
    with pytest.raises(ValueError):
        QuorumTimestampAuthority([_FakeMember("a"), _FakeMember("a")], 2)


def test_anchor_load_files_refuse_garbage(tmp_path):
    priv, pub = SIGN_ALGORITHMS[DEFAULT_SIGN_ALG].generate_keypair()
    log = LocalReferenceLog(log_priv=priv, log_pub=pub)
    bad = tmp_path / "ext.jsonl"
    bad.write_text(json.dumps(
        {"t": "extanchor", "root": "ab" * 32, "index": 0, "proof": [],
         "self_attested": True, "secret": "ride",
         "sth": {"tree_size": 1, "root_hash": "00" * 32,
                 "timestamp": "20260101T000000Z",
                 "sig_alg": DEFAULT_SIGN_ALG, "key_id": "x",
                 "signature": "AA=="}}) + "\n", encoding="utf-8")
    with pytest.raises(ValueError):
        ExternalTransparencyAnchor.load(
            str(bad), external_pub_pem=pub, transport=log,
            self_attested=True)
    bad2 = tmp_path / "notary.jsonl"
    bad2.write_text(json.dumps({"t": "leaf", "i": 5, "h": "00" * 32})
                    + "\n" + json.dumps(
                        {"t": "root", "root_index": 7, "leaf_count": 0,
                         "root_hash": "00" * 32, "provenance": None})
                    + "\n", encoding="utf-8")
    with pytest.raises(ValueError):
        ChainHeadNotary.load(str(bad2))
    bad3 = tmp_path / "transparency.jsonl"
    bad3.write_text("[1,2]\n", encoding="utf-8")
    with pytest.raises(ValueError):
        TransparencyAnchorLog.load(str(bad3), anchor_pub=pub)
