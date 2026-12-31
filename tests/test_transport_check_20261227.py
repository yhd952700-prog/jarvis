"""transport-check 2026-12-27 guards (probe-proven first).

Duck/descriptor/metaclass transports judged OK then crashed late on
__enter__; descriptor hooks ran inside the judge; instance-shadowed
handle_request/close judged by class only. Sync proof accepted evil
ts/list shapes and unbounded stored hashes; seal/open accepted
NaN/duplicate-key payloads.
"""
import time

import httpx
import pytest


def _mt():
    return httpx.MockTransport(
        lambda r: httpx.Response(200, text="ok", request=r))


def test_transport_must_be_real_base_transport_no_hooks():
    from src.common.http_client import http_request, httpx_client

    class Duck:
        def handle_request(self, request):
            return httpx.Response(200, request=request)

        def close(self):
            pass

    ran = []

    class Desc:
        def __get__(self, obj, objtype=None):
            ran.append(1)
            return lambda req: httpx.Response(200, request=req)

    class EvilDesc:
        handle_request = Desc()

        def close(self):
            pass

    class BoomDesc:
        def __get__(self, obj, objtype=None):
            raise RuntimeError("sk-secret-desc")

    class EvilBoom:
        handle_request = BoomDesc()

        def close(self):
            pass

    class Meta(type):
        @property
        def handle_request(cls):
            ran.append(2)
            return lambda req: httpx.Response(200, request=req)

    class EvilMeta(metaclass=Meta):
        def close(self):
            pass

    class StaticT:
        @staticmethod
        def handle_request(request):
            return httpx.Response(200, request=request)

        def close(self):
            pass

    class AsyncT(httpx.AsyncBaseTransport):
        async def handle_async_request(self, request):
            return httpx.Response(200, request=request)

    for bad in (Duck(), EvilDesc(), EvilBoom(), EvilMeta(), StaticT(),
                AsyncT(), object(), "x", 1):
        with pytest.raises((ValueError, TypeError)) as exc:
            httpx_client(bad, trust_env=False)
        assert "sk-secret" not in str(exc.value)
    assert ran == []

    # Real transports still work end to end.
    resp = http_request("GET", "https://example.com/", transport=_mt(),
                        trust_env=False)
    assert resp.status_code == 200

    class Sub(httpx.BaseTransport):
        def handle_request(self, request):
            return httpx.Response(201, text="sub", request=request)

    resp = http_request("GET", "https://example.com/", transport=Sub(),
                        trust_env=False)
    assert resp.status_code == 201

    # auth_flow descriptor hooks likewise never run in the judge;
    # real httpx Auth still accepted.
    class EvilAuth:
        auth_flow = Desc()

    with pytest.raises((ValueError, TypeError)):
        httpx_client(_mt(), auth=EvilAuth(), trust_env=False)
    assert ran == []
    client = httpx_client(_mt(), auth=httpx.BasicAuth("u", "p"),
                          trust_env=False)
    client.close()


def test_transport_instance_shadow_rejected():
    from src.common.http_client import httpx_client

    class Good(httpx.BaseTransport):
        def handle_request(self, request):
            return httpx.Response(200, request=request)

    for attr, value in (("handle_request", "garbage"),
                        ("handle_request", lambda r: None),
                        ("close", lambda: None),
                        ("__enter__", lambda s: s)):
        good = Good()
        setattr(good, attr, value)
        with pytest.raises((ValueError, TypeError)):
            httpx_client(good, trust_env=False)

    # Descriptor-defined handle on a BaseTransport subclass: hook
    # must not run during judging.
    ran = []

    class Desc:
        def __get__(self, obj, objtype=None):
            ran.append(1)
            return lambda req: httpx.Response(200, request=req)

    class EvilSub(httpx.BaseTransport):
        handle_request = Desc()

    with pytest.raises((ValueError, TypeError)):
        httpx_client(EvilSub(), trust_env=False)
    assert ran == []


def test_sync_proof_exact_and_bounded():
    from src.sync.transport import (
        ClientSession, TransportError, token_hash, verify_proof)

    tok = "pair-token-123456"
    th = token_hash(tok)
    cs = ClientSession(tok)
    h = cs.proof_headers("GET", "/peer/handshake")
    args = ("GET", "/peer/handshake", h["X-Jarvis-Sync-Ts"],
            h["X-Jarvis-Sync-Nonce"], h["X-Jarvis-Sync-Pub"],
            h["X-Jarvis-Sync-Proof"])
    verify_proof([th], *args)

    class ES(str):
        def strip(self):
            return str(int(time.time()))

    class EL(list):
        def __iter__(self):
            return iter([th])

    bad_calls = [
        lambda: verify_proof([th], "GET", "/peer/handshake", ES("0"),
                             args[3], args[4], args[5]),
        lambda: verify_proof(EL(), *args),
        lambda: verify_proof(["00" * 32] * 5000, *args),
        lambda: verify_proof([th], "GET", "/peer/handshake",
                             "9" * 100, args[3], args[4], args[5]),
        lambda: verify_proof([th], "GET", "/peer/handshake",
                             args[2], ES(args[3]), args[4], args[5]),
    ]
    for call in bad_calls:
        with pytest.raises(TransportError):
            call()


def test_sync_seal_open_strict_json():
    from src.sync.transport import (
        ClientSession, ServerHandshake, TransportError, seal_request)

    cs = ClientSession("pair-token-123456")
    srv = ServerHandshake()
    env = seal_request(cs, srv.pub_b64, "POST", "/x", {"a": 1})
    assert srv.open_request("POST", "/x", env) == {"a": 1}

    evil = type("ED", (dict,), {"items": lambda s: [("a", 1)]})()
    for payload in (evil, {"a": float("nan")}, {"a": float("inf")},
                    {"a": object()}, ["not-dict"]):
        with pytest.raises(TransportError):
            seal_request(cs, srv.pub_b64, "POST", "/x", payload)

    # Duplicate-key / NaN plaintext sealed by a foreign peer is
    # rejected on open, never last-wins.
    import base64
    import secrets as _secrets

    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    from src.sync import transport as t

    key = b"k" * 32

    def enc(raw):
        nonce = _secrets.token_bytes(12)
        return base64.b64encode(
            nonce + AESGCM(key).encrypt(nonce, raw, b"aad")).decode()

    for raw in (b'{"a":1,"a":2}', b'{"a":NaN}', b'{"a":1e999}',
                b'{"a":' + b"[" * 500 + b"1" + b"]" * 500 + b"}"):
        with pytest.raises(TransportError):
            t._open(key, enc(raw), b"aad")

    # Fake client object cannot seal.
    class Fake:
        _private = cs._private
        pub_b64 = cs.pub_b64

    with pytest.raises(TransportError):
        seal_request(Fake(), srv.pub_b64, "POST", "/x", {"a": 1})
