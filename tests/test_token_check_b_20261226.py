"""Token check B 2026-12-26: token shapes must fail closed.

Probes before the fix: bearer extraction accepted tokens with
embedded spaces/newlines and unbounded length; minting accepted
empty/list subjects, bare-string roles/permissions (substring
checks downstream), list metadata and hundred-kilobyte claims;
exp leeway was applied in the wrong direction (tokens were
rejected *before* expiry); introspection reported expired and
revoked-refresh tokens active; validate_token without an
expected type ignored refresh revocations; revocation rows with
NaN/garbage expiry crashed or silently never matched, list JTIs
were str()-ified, and revoke_token trusted an unverified JWT so
a forged token could revoke a victim JTI; handler config garbage
(algorithm/TTL/leeway) crashed late or minted 1-second tokens;
create_token_pair reported the configured TTL, not the clamped
one; stored pairing rows with garbage attempts / non-dict rows
crashed claim; sync pairing verification str()-ified tokens and
stored device token_jtis garbage crashed device revocation.
"""
from __future__ import annotations

import pytest

from src._time import stable_now_epoch
from src.gateway.policy import extract_bearer_token
from src.security.jwt_handler import JWTHandler, RevocationStore, TokenType


@pytest.fixture()
def handler(tmp_path, monkeypatch):
    monkeypatch.setenv(
        "JARVIS_JWT_REVOCATION_DB", str(tmp_path / "revoke.db"))
    return JWTHandler(algorithm="HS256", secret_key=("kx9v-q2mz" + "8pl4-wr7t" + "y3nb-6sd1" + "fg5h-j0kq"))


def _sign(handler, **claims):
    import jwt as pyjwt

    now = int(stable_now_epoch())
    payload = {
        "sub": "alice", "iss": handler.issuer, "aud": handler.audience,
        "exp": now + 600, "iat": now, "nbf": now, "jti": "jti-1",
        "token_type": "access", "scopes": [], "roles": [],
        "permissions": [], "metadata": {},
    }
    payload.update(claims)
    return pyjwt.encode(payload, handler._secret_key, algorithm="HS256")


def test_bearer_shape_judged():
    assert extract_bearer_token("Bearer abc.def-1_2") == "abc.def-1_2"
    assert extract_bearer_token("Bearer abc def") is None
    assert extract_bearer_token("Bearer abc\ndef") is None
    assert extract_bearer_token("Bearer " + "a" * 100000) is None
    assert extract_bearer_token("Bearer  abc") == "abc"


def test_mint_shapes_rejected_and_claims_cleaned(handler):
    for kwargs in (
        {"subject": ""}, {"subject": ["alice"]},
        {"subject": "a" * 1000}, {"subject": "alice\nbob"},
    ):
        with pytest.raises(ValueError):
            handler.create_token(**kwargs)
    with pytest.raises(ValueError):
        handler.create_token("alice", permissions="admin")
    with pytest.raises(ValueError):
        handler.create_token("alice", roles="admin")
    with pytest.raises(ValueError):
        handler.create_token("alice", metadata=["x"])
    with pytest.raises(ValueError):
        handler.create_token("alice", metadata={"x": "y" * 100000})
    with pytest.raises(ValueError):
        handler.create_token("alice", token_type="bogus")
    # Signed-but-garbage claims read cleaned, never substring-able.
    payload = handler.validate_access_token(_sign(
        handler, permissions="admin", roles="admin",
        scopes="admin", metadata=["x"]))
    assert payload.permissions == []
    assert payload.roles == []
    assert payload.scopes == []
    assert payload.metadata == {}


def test_leeway_direction_and_handler_config(handler, tmp_path, monkeypatch):
    now = int(stable_now_epoch())
    # Expired 10s ago, leeway 30: still valid. Expiring in 10s: valid.
    assert handler.validate_access_token(
        _sign(handler, exp=now - 10, iat=now - 600,
              nbf=now - 600)).sub == "alice"
    assert handler.validate_access_token(
        _sign(handler, exp=now + 10)).sub == "alice"
    with pytest.raises(Exception):
        handler.validate_access_token(_sign(
            handler, exp=now - 100, iat=now - 600, nbf=now - 600))
    monkeypatch.setenv(
        "JARVIS_JWT_REVOCATION_DB", str(tmp_path / "r2.db"))
    for kwargs in (
        {"algorithm": "none"}, {"algorithm": "HS999"},
        {"algorithm": "HS256", "secret_key": "x" * 40,
         "access_ttl": "abc"},
        {"algorithm": "HS256", "secret_key": "x" * 40,
         "access_ttl": True},
        {"algorithm": "HS256", "secret_key": "x" * 40,
         "leeway": "abc"},
        {"algorithm": "HS256", "secret_key": "x" * 40,
         "leeway": 10 ** 9},
        {"algorithm": "HS256", "private_key": b"p",
         "public_key": b"q"},
        {"algorithm": "RS256", "private_key": b"p"},
    ):
        with pytest.raises(ValueError):
            JWTHandler(**kwargs)


def test_introspect_and_revoked_refresh(handler):
    now = int(stable_now_epoch())
    expired = _sign(handler, exp=now - 100, iat=now - 200,
                    nbf=now - 200, jti="expired-1")
    assert handler.introspect_token(expired) == {"active": False}
    refresh, payload = handler.create_token(
        "alice", token_type=TokenType.REFRESH,
        metadata={"kind": "human"})
    handler.revoke_refresh_token(payload.jti)
    assert handler.introspect_token(refresh) == {"active": False}
    with pytest.raises(Exception):
        handler.validate_token(refresh)


def test_revocation_shapes_and_forged_revoke(handler, tmp_path):
    store = RevocationStore(str(tmp_path / "store.db"))
    store.add("jti-nan", expires_at=float("nan"))
    assert store.contains("jti-nan") is True
    store.add("jti-garbage", expires_at="garbage")
    assert store.contains("jti-garbage") is True
    with pytest.raises(ValueError):
        store.add(["x"])
    with pytest.raises(ValueError):
        store.add("jti-k", kind="bogus")
    with pytest.raises(ValueError):
        store.add("jti-s", subject=["alice"])
    assert store.contains(["x"]) is False
    # A forged (wrong-secret) token cannot revoke a victim JTI.
    import jwt as pyjwt

    forged = pyjwt.encode(
        {"sub": "victim", "jti": "victim-jti", "token_type": "access",
         "exp": int(stable_now_epoch()) + 9999},
        "wrong-secret-wrong-secret-wrong-secret", algorithm="HS256")
    assert handler.revoke_token(forged) is False
    assert handler._revocations.contains("victim-jti", "access") is False


def test_pair_reports_actual_ttl(tmp_path, monkeypatch):
    monkeypatch.setenv(
        "JARVIS_JWT_REVOCATION_DB", str(tmp_path / "pair.db"))
    handler = JWTHandler(algorithm="HS256", secret_key=("kx9v-q2mz" + "8pl4-wr7t" + "y3nb-6sd1" + "fg5h-j0kq"),
                         access_ttl=100 * 24 * 3600, refresh_ttl=100 * 24 * 3600)
    pair = handler.create_token_pair("alice", metadata={"kind": "human"})
    assert pair["expires_in"] <= 7 * 24 * 3600
    assert pair["refresh_expires_in"] <= 30 * 24 * 3600


def test_pairing_stored_garbage_and_sync_shapes(monkeypatch, tmp_path):
    from src.gateway import cross_device, device_registry

    now = stable_now_epoch()
    data = {
        "pairing_codes": [
            "garbage-row",
            {"code_hash": device_registry.hash_value("12345678"),
             "principal": "alice", "created_at": now,
             "expires_at": now + 300, "attempts": "garbage",
             "used_at": None},
            {"code_hash": device_registry.hash_value("87654321"),
             "principal": "alice", "created_at": now,
             "expires_at": now + 300, "attempts": 0,
             "used_at": None},
        ],
        "devices": [],
    }
    monkeypatch.setattr(
        device_registry, "mutate",
        lambda fn: (fn(data), data)[1])
    monkeypatch.setattr(
        cross_device, "_require_local_or_relay", lambda request: None)
    monkeypatch.setattr(
        cross_device, "relay_authorized", lambda request: False)
    monkeypatch.setattr(
        cross_device, "_audit_device_event", lambda *a, **k: True)
    monkeypatch.setattr(
        cross_device.device_connection, "note_device_connected",
        lambda *a, **k: None)
    # Wrong code against garbage attempts: clean 403, no crash.
    with pytest.raises(Exception) as excinfo:
        cross_device.claim_pairing_code(
            cross_device.PairClaim(code="00000000"), request=None)
    assert getattr(excinfo.value, "status_code", None) == 403
    # The good code still claims (garbage-attempts row pruned).
    outcome = cross_device.claim_pairing_code(
        cross_device.PairClaim(code="87654321"), request=None)
    assert outcome["principal"] == "alice"

    # Sync pairing: non-string / oversized tokens never verify,
    # stored garbage hashes never match.
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path))
    from src.sync import state as sync_state

    token = sync_state.create_pairing_token(owner="alice")
    assert sync_state.verify_pairing_token(token) is True
    assert sync_state.verify_pairing_token(["x"]) is False
    assert sync_state.verify_pairing_token("a" * 100000) is False
    state = sync_state.load_state()
    state["pairing_token_hashes"] = "garbage-string"
    sync_state.save_state(state)
    assert sync_state.verify_pairing_token(token) is False

    # Device token_jtis garbage: record/revoke never crash.
    device = {"device_id": "dev-1", "token_jtis": "garbage"}
    device_registry.record_token_jtis(
        data, device, access_jti="a1", refresh_jti="r1")
    assert device["token_jtis"][-1]["access_jti"] == "a1"
    device["token_jtis"] = ["garbage", {"access_jti": ["x"]}]
    assert device_registry.revoke_device_record(device) >= 0
