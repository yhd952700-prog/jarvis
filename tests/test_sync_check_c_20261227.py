"""sync-check residual guards c: envelope/proof clock, bundle shape, status."""
import time

import pytest


def test_proof_clock_garbage_never_bypasses_expiry():
    from src.sync.transport import (TransportError, make_proof, token_hash,
                                    verify_proof)
    ts = int(time.time()) - 100000
    proof = make_proof("tok", "GET", "/p", ts, "n" * 32, "A" * 44)
    for bad_now in (float("nan"), float("inf"), {"x": 1}, "now", True):
        with pytest.raises(TransportError):
            verify_proof([token_hash("tok")], "GET", "/p", ts,
                         "n" * 32, "A" * 44, proof, now=bad_now)
    with pytest.raises(TransportError):
        verify_proof([token_hash("tok")], {"m": 1}, "/p", ts,
                     "n" * 32, "A" * 44, proof, now=ts)
    with pytest.raises(TransportError):
        verify_proof("bare-string-hashes", "GET", "/p", ts,
                     "n" * 32, "A" * 44, proof, now=ts)


def test_token_and_envelope_shapes_judged():
    from src.sync.transport import (ClientSession, ServerHandshake,
                                    TransportError, seal_response, token_hash)
    with pytest.raises(TransportError):
        token_hash({"secret": "x"})
    with pytest.raises(TransportError):
        ClientSession({"secret": "x"})
    client = ClientSession("tok")
    for bad in (["x"], "str", None, {"v": 999, "pub": "x", "ct": "y"},
                {"v": True, "pub": "x", "ct": "y"},
                {"pub": "x", "ct": "y"}):
        with pytest.raises(TransportError):
            client.open_response("GET", "/p", bad)
    with pytest.raises(TransportError):
        ServerHandshake().open_request("POST", "/p", ["x"])
    env = seal_response(client.pub_b64, "GET", "/p", {"ok": 1})
    assert client.open_response("GET", "/p", env) == {"ok": 1}
    env["v"] = "evil"
    with pytest.raises(TransportError):
        client.open_response("GET", "/p", env)
    with pytest.raises(TransportError):
        seal_response(client.pub_b64, "GET", "/p", [1, 2])


def test_bundle_shape_whitelist_and_build_judged():
    from src.sync.engine import (build_bundle, bundle_sha, make_entity,
                                 verify_bundle)
    with pytest.raises(ValueError):
        build_bundle({"x": 1}, "owner", [])
    with pytest.raises(ValueError):
        build_bundle("node", "owner", "abc")
    bundle = build_bundle("node", "owner", [])
    verify_bundle(bundle, expected_owner="owner")
    for mutate in (
            lambda b: b.update(extra_secret="leak"),
            lambda b: b.update(created_at={"x": 1}),
            lambda b: b.update(node_id=["n"]),
            lambda b: b.update(collect_errors={"k": {"secret": "x"}}),
            lambda b: b.update(collect_errors="junk"),
    ):
        bad = build_bundle("node", "owner", [])
        mutate(bad)
        bad["bundle_sha256"] = bundle_sha(bad)
        with pytest.raises(ValueError):
            verify_bundle(bad, expected_owner="owner")
    with pytest.raises(ValueError):
        make_entity("k", "i", "2026-01-01", {}, crdt="!!!notb64")
    with pytest.raises(ValueError):
        make_entity("k", "i", "2026-01-01", {"b": object()})


def test_status_garbage_state_never_crashes_or_rides(monkeypatch):
    from src.sync import service
    monkeypatch.setattr(service.sync_state, "load_state", lambda: {
        "enabled": True, "node_id": {"secret": "x"}, "peers": "abc",
        "pairing_token_hashes": "abcd", "crdt_docs": [1, 2, 3]})
    status = service.sync_status("owner1")
    assert status["peers"] == [] and status["pairing_tokens_issued"] == 0
    assert status["tracked_entities"] == 0
    assert isinstance(status["node_id"], str)
    monkeypatch.setattr(service.sync_state, "load_state", lambda: {
        "enabled": True,
        "peers": [{"name": "a", "token": {"secret": "x"}}, "junk", 42],
        "pairing_token_hashes": [], "crdt_docs": {}})
    status = service.sync_status("owner1")
    assert len(status["peers"]) == 1
    assert status["peers"][0]["has_token"] is False
    assert status["plaintext_token_peers"] == 0


def test_http_response_and_handshake_shapes(monkeypatch):
    from src.sync import service
    from src.sync.transport import TransportError
    monkeypatch.setattr(service, "_http_raw", lambda *a, **k: ["junk"])

    class Client:
        pub_b64 = "x"

        def proof_headers(self, m, p):
            return {}

        def open_response(self, m, p, env):
            raise TransportError("bad envelope")

    with pytest.raises(RuntimeError):
        service._peer_pull("http://peer", Client())
    with pytest.raises(RuntimeError):
        service._peer_push("http://peer", Client(), {"entities": []})
