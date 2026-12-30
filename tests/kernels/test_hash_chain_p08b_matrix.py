"""P0-8b — unit tests for the per-chain matrix facts (HC-09 / HC-10 / HC-11).

These complement ``scripts/verify_p08b_chain_matrix.py`` (the runtime probe):
they are fast, pure in-memory unit tests over the two memory-only chains and the
MAC registry, so the matrix facts are ALSO asserted inside the normal pytest run
and not only by the standalone guard.

Facts asserted here are the ones the containment requires per chain:
  * canonicalization (which fields are hashed, and how they are serialised);
  * prev_hash participation (included in, or excluded from, the hash input);
  * algorithm in use;
  * fail-closed behaviour where a dispatch mechanism exists.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from enum import Enum

import pytest

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from src.security.audit_logger import CryptoAuditLogger, CryptoOperation  # noqa: E402
)
from src.kernels.identity._persistence import (  # noqa: E402
    compute_row_tag,
    tag_matches,
    DEFAULT_MAC_ALG,
)


def _canon(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


def _sha256(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# HC-09 — security/audit_logger (memory-only)
# ---------------------------------------------------------------------------
def test_hc09_algorithm_and_canonical_exclude_prev_hash() -> None:
    op = next(iter(CryptoOperation))
    logger = CryptoAuditLogger(component_name="pytest-p08b")
    e1 = logger.log(op, key_name="k1", success=True)
    e2 = logger.log(op, key_name="k2", success=True)

    # Canonical form: to_dict() minus event_hash/prev_event_hash/hash_alg.
    # P0-8c added ``hash_alg``; it is metadata ABOUT the hash and is popped, so
    # the canonical -- and therefore every existing hash -- is unchanged.
    canonical = e2.to_dict()
    canonical.pop("event_hash", None)
    canonical.pop("prev_event_hash", None)
    canonical.pop("hash_alg", None)
    assert _sha256(_canon(canonical)) == e2.event_hash, (
        "HC-09 canonicalization changed: hash no longer equals "
        "sha256(json(to_dict minus event_hash/prev_event_hash/hash_alg))"
    )
    # prev_event_hash is linkage only -- never part of the hash input.
    assert e2.prev_event_hash == e1.event_hash
    assert logger.verify_chain() is True


def test_hc09_declares_algorithm_and_is_fail_closed() -> None:
    """P0-8c: HC-09 declares its algorithm and refuses an unknown one.

    Replaces the earlier ``test_hc09_has_no_algorithm_declaration``, which
    pinned the pre-P0-8c truth (hard-coded sha256, no dispatch). That fact is
    no longer true and asserting it would freeze the matrix in the wrong state.
    """
    op = next(iter(CryptoOperation))
    logger = CryptoAuditLogger(component_name="pytest-p08b")
    e1 = logger.log(op, key_name="k1", success=True)

    assert e1.hash_alg == "sha256"

    # Pre-condition: the event is INTACT under sha256, so a silent sha256
    # fallback would make the tampered-algorithm case verify -- it must not.
    canon = e1.to_dict()
    canon.pop("event_hash", None)
    canon.pop("prev_event_hash", None)
    canon.pop("hash_alg", None)
    assert _sha256(_canon(canon)) == e1.event_hash

    # Unknown declared algorithm -> fail closed, NEVER recomputed with sha256.
    e1.hash_alg = "sha3-512-not-registered"
    assert logger.verify_chain() is False

    # compute_hash() itself refuses rather than falling back.
    with pytest.raises(ValueError):
        e1.compute_hash()


# ---------------------------------------------------------------------------
# HC-10 — security/audit_policy (memory-only)
# ---------------------------------------------------------------------------








# ---------------------------------------------------------------------------
# HC-11 — kernels/identity MAC (A3 template; NOT a hash chain)
# ---------------------------------------------------------------------------
def test_hc11_mac_declares_its_algorithm_and_is_fail_closed() -> None:
    entry = {"principal": "ceo", "kind": "human"}
    key = "pytest-integrity-key"

    tag = compute_row_tag(entry, key)
    # The algorithm travels inside the tag, so the record says how to verify it.
    assert tag is not None and tag.startswith(DEFAULT_MAC_ALG + ":"), tag

    assert tag_matches(entry, key, tag) is True

    # Unknown algorithm -> refused, NOT recomputed with the default.
    assert tag_matches(entry, key, "sha512-unknown:" + tag.split(":")[-1]) is False

    # Bare digest with no algorithm identifier -> refused.
    assert tag_matches(entry, key, tag.split(":")[-1]) is False

    # Tampered row -> rejected.
    assert tag_matches(dict(entry, principal="attacker"), key, tag) is False
