"""Expiry residual guards (expiry-check 20261226).

Sweep1/2 wired epoch/ISO/TTL judgement to src/common/expiry.py;
these residual surfaces still coerced garbage into never-expire
or crashed: license falsy expires, a2b inf timestamps, election
NaN/inf lease duration, toast NaN now/expires, fence NaN/inf TTL.
"""
import base64
import math

import pytest


def _license_keys():
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import (
        Ed25519PrivateKey,
    )

    key = Ed25519PrivateKey.generate()
    priv = base64.b64encode(key.private_bytes(
        serialization.Encoding.Raw, serialization.PrivateFormat.Raw,
        serialization.NoEncryption())).decode()
    pub = base64.b64encode(key.public_key().public_bytes(
        serialization.Encoding.Raw, serialization.PublicFormat.Raw)).decode()
    return priv, pub


def test_license_falsy_or_garbage_expiry_never_valid():
    from src.licensing import license as lic

    priv, pub = _license_keys()
    # None/empty = permanent by documented contract; other falsy
    # shapes are malformed, never a permanent licence.
    for expires in (0, False, [], {}, ["2099-01-01"]):
        payload = lic.issue_license(priv, licensee="x", expires_at=expires)
        result = lic.verify_license_payload(
            payload, public_key_b64=pub, revoked=set())
        assert result["status"] == "invalid", expires
    payload = lic.issue_license(priv, licensee="x", expires_at=None)
    assert lic.verify_license_payload(
        payload, public_key_b64=pub, revoked=set())["status"] == "valid"
    # Bare-string features is one feature, not per-character.
    payload = lic.issue_license(priv, licensee="x", features="sync")
    assert payload["features"] == ["sync"]
    # Garbage today must not crash the verifier.
    payload = lic.issue_license(
        priv, licensee="x", expires_at="2099-01-01")
    result = lic.verify_license_payload(
        payload, public_key_b64=pub, revoked=set(), today="2099-01-01")
    assert result["status"] in ("valid", "invalid")


def test_a2b_infinite_or_bool_timestamps_fail_closed(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_A2B_STATE_FILE", str(tmp_path / "a2b.json"))
    import src.gateway.a2b as a2b
    import src.workflow.store as store_mod

    for created, expires in (
            (math.inf, math.inf), (0, math.inf), (True, True),
            ("9999999999", "9999999999")):
        class _Store:
            def get_approval(self, approval_id):
                return {"approval_id": approval_id, "operation": "op",
                        "status": "approved", "submitted_by": "root",
                        "approvers": ["root"], "created_at": created,
                        "expires_at": expires, "run_id": ""}

            def get_run(self, run_id):
                return None

        monkeypatch.setattr(store_mod, "get_workflow_store", lambda: _Store())
        record = a2b.verify_approval_before_action(
            "apr_x", "op", actor="root")
        assert record["verdict"] == "not_approved", (created, expires)


def test_election_garbage_duration_never_leader():
    from src.distribution.election import LeaderElection

    class _Lease:
        def acquire(self, contestant, ttl):
            return True, 1

        def validate(self, contestant, token):
            return True

        def renew(self, contestant, token, ttl):
            return 2

        def release(self, contestant, token):
            pass

    for duration in (math.nan, math.inf, -1000, 0, True, "10000", [10000]):
        with pytest.raises(ValueError):
            LeaderElection(lease_duration=duration, lease=_Lease())
    for renewal in (math.nan, math.inf, -1, True, "5000"):
        with pytest.raises(ValueError):
            LeaderElection(renewal_deadline=renewal, lease=_Lease())
    election = LeaderElection(
        lease_duration=2000, renewal_deadline=60000, lease=_Lease())
    assert election.start_election("node-1") is True
    assert election.is_leader("node-1") is True
    election.step_down("node-1")
    # Mutated expiry garbage demotes instead of staying leader.
    election = LeaderElection(lease=_Lease())
    assert election.start_election("node-1") is True
    election._expires_at = math.nan
    assert election.is_leader("node-1") is False


def test_toast_garbage_now_and_rows_fail_closed():
    from src.common.toast_spec import expire, make_toast, merge_stack

    for now in (math.nan, math.inf, True, "5", [5]):
        with pytest.raises(ValueError):
            make_toast("info", "hi", now=now)
    active, expired = expire(
        [{"expires_at": math.nan, "title": "nan"},
         {"expires_at": "9999", "title": "str"},
         {"title": "missing"}, "junk",
         {"expires_at": 50, "title": "old"},
         {"expires_at": 500, "title": "live"}], now=100)
    assert [t["title"] for t in active] == ["live"]
    assert [t.get("title") for t in expired if isinstance(t, dict)] == ["nan", "str", "missing", "old"]
    assert len(expired) == 5  # junk row goes to center, never silently dropped
    with pytest.raises(ValueError):
        expire([], now=math.nan)
    stack, overflow = merge_stack(
        ["junk", {"dedupe_key": "k", "count": "x", "expires_at": 1}],
        {"dedupe_key": "k", "expires_at": 2})
    assert overflow == []
    merged = [t for t in stack if isinstance(t, dict)]
    assert merged[0]["count"] == 2 and merged[0]["expires_at"] == 2


def test_fence_garbage_ttl_never_installs_or_renews():
    from src.kernels.execution.fence import (
        InMemoryExecutorLease,
        StaleExecutorError,
    )

    for ttl in (math.nan, math.inf, -1, 0, True, "30", [30]):
        lease = InMemoryExecutorLease()
        with pytest.raises((ValueError, StaleExecutorError)):
            lease.acquire("exec-1", "owner", ttl, ())
        assert lease.known_executor("exec-1") is False
    lease = InMemoryExecutorLease()
    token = lease.acquire("exec-1", "owner", 30, ())
    assert lease.validate("exec-1", token) is True
    for ttl in (math.nan, math.inf, -1, True, "30"):
        with pytest.raises((ValueError, StaleExecutorError)):
            lease.renew("exec-1", token, ttl)
    assert lease.validate("exec-1", token) is True
    with pytest.raises(ValueError):
        InMemoryExecutorLease(heartbeat_timeout=math.nan)
