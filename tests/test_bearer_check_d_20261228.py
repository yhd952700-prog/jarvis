"""bearer-check-d guards: punctuation-only bearer shadow, weak-word
+digits shared secrets, garbage-header shadow on rate-limit/SSE/WS
faces (policy extract falls through; these faces must too)."""
from types import SimpleNamespace

from src.common.token_value import bearer_token_or_none, shared_secret_or_none


def test_punctuation_only_bearer_is_garbage():
    for bad in ("Bearer .", "Bearer ..", "Bearer -._~", "Bearer +/",
                "Bearer -", "Bearer ~"):
        assert bearer_token_or_none(bad) is None, bad
    assert bearer_token_or_none("Bearer abc.def.ghi") == "abc.def.ghi"
    from src.gateway.policy import extract_bearer_token
    assert extract_bearer_token("Bearer ..", "Bearer abc.def.ghi") \
        == "abc.def.ghi"


def test_weak_word_plus_digits_shared_secret_refused():
    for bad in ("letmein123456789", "qwerty1234567890",
                "admin12345678901", "secret1234567890",
                "p@ssw0rd12345678", "changeme12345678",
                "password12345678"):
        assert shared_secret_or_none(bad) is None, bad
    assert shared_secret_or_none("Xk9$mQ2!vR7#zL4&pW") \
        == "Xk9$mQ2!vR7#zL4&pW"


class _Headers(dict):
    def get(self, key, default=None):
        return super().get(key.lower(), default)


def _request(headers, query=None):
    return SimpleNamespace(
        headers=_Headers({k.lower(): v for k, v in headers.items()}),
        query_params=query or {},
        client=SimpleNamespace(host="203.0.113.9"),
        url=SimpleNamespace(path="/v1/chat"),
        scope={"headers": []})


def test_rate_limiter_garbage_private_header_falls_through(monkeypatch):
    import src.security.api_keys as api_keys
    monkeypatch.setattr(
        api_keys, "validate_api_key",
        lambda tok: SimpleNamespace(id="k1") if tok == "validkey123" else None)
    from src.gateway.rate_limiter import RateLimiter
    limiter = RateLimiter.__new__(RateLimiter)
    req = _request({"X-Jarvis-Token": "Bearer !!!",
                    "Authorization": "Bearer validkey123"})
    base, key_obj = limiter._identity(req)
    assert base == "key:k1" and key_obj is not None


def test_avatar_sse_garbage_authorization_falls_to_query(monkeypatch):
    import src.gateway.policy as policy
    seen = {}

    def fake_require(x, legacy, authorization):
        seen["authorization"] = authorization
        return {"sub": "u1"}

    monkeypatch.setattr(policy, "require_bearer_payload", fake_require)
    import src.api.avatar_state_api as avatar
    monkeypatch.setattr(avatar, "require_account_principal",
                        lambda payload: payload)
    req = _request({"Authorization": "Bearer !!!"},
                   query={"token": "abc.def.ghi"})
    avatar._stream_context(req)
    assert seen["authorization"] == "Bearer abc.def.ghi"


def test_a2a_ws_garbage_authorization_falls_to_query(monkeypatch):
    import src.gateway.policy as policy
    seen = {}

    def fake_require(x, legacy, authorization):
        seen["authorization"] = authorization
        return {"sub": "u1"}

    monkeypatch.setattr(policy, "require_bearer_payload", fake_require)
    monkeypatch.setattr(policy, "_human_claims", lambda payload: None)
    import src.gateway.a2a as a2a
    monkeypatch.setattr(a2a, "require_account_principal",
                        lambda payload: payload)
    ws = _request({"Authorization": "Bearer !!!"},
                  query={"token": "abc.def.ghi"})
    assert a2a._ws_viewer(ws) == {"sub": "u1"}
    assert seen["authorization"] == "Bearer abc.def.ghi"
