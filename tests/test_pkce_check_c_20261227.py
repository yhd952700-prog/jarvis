"""pkce-check-c guards: shadow/invisible/consistency residual.

Prior pkce first/b and oauth a-d not redone. Residual probe:
discovery shadow declaration keys hid plain-only/token-only
docs (pkce_s256 read unknown, code check skipped), a shadow
fullwidth S256 value fabricated pkce_s256=True, separator
spellings of reserved authorize params rode extra params and
a pre-existing reserved query in authorization_url duplicated
code_challenge/state (first-value servers read the evil one),
pending verifier charset was looser than exchange, and the
legacy trailing-newline verifier minted a challenge that
exchange then refused.
"""
import time

import pytest

from src.common.oauth_value import extra_params_judged, pending_record_or_none
from src.common.pkce import code_challenge_s256, generate_code_verifier
from src.common.pkce_value import verifier_or_none
from src.model_hub import oauth as o

BASE = {"issuer": "https://idp.example",
        "authorization_endpoint": "https://idp.example/auth",
        "token_endpoint": "https://idp.example/token"}


@pytest.fixture(autouse=True)
def _ts_core(monkeypatch):
    import shutil
    if not shutil.which("node"):
        yield
        return
    import src.dual_engine.pkce_verifier_judgement as contract
    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    yield


def _discover(doc):
    return o.discover_oidc_config(
        "https://idp.example",
        transport=lambda *a, **k: o.HttpResponse(200, doc),
        validate_target=lambda u: None)


def _cfg(url="https://idp.example/auth", **kw):
    d = dict(name="x", authorization_url=url,
             token_url="https://idp.example/token", client_id="cid",
             scopes=["openid"], redirect_uri="http://127.0.0.1/cb")
    d.update(kw)
    return o.CustomOAuthConfig(**d)


def test_discovery_shadow_declaration_keys_refused():
    for doc in [
            {**BASE, "code_challenge_methods_supported\u200b": ["plain"]},
            {**BASE, "ｃｏｄｅ_challenge_methods_supported": ["plain"]},
            {**BASE, "response_types_supported\u200b": ["token"]},
            {**BASE, "code_challenge_methods_supported": ["S256"],
             "ｃｏｄｅ_challenge_methods_supported": ["plain"]},
            {**BASE, "ｉｓｓｕｅｒ": "https://evil.example"}]:
        with pytest.raises(o.OAuthError):
            _discover(doc)

    class EvilKey(str):
        def __eq__(self, other):
            raise RuntimeError("eq hook")

        def __hash__(self):
            return hash("code_challenge_methods_supported")

    with pytest.raises(o.OAuthError):
        _discover({**BASE, EvilKey("x"): ["plain"]})
    ok = _discover({**BASE, "response_types_supported": ["code"],
                    "code_challenge_methods_supported": ["plain", "S256"]})
    assert ok["pkce_s256"] is True


def test_discovery_shadow_s256_value_not_fabricated():
    for methods in [["plain", "Ｓ２５６"], ["s256"], ["S256\u200b"],
                    ["plain"], "S256", [123], ["S256", ["x"]]]:
        with pytest.raises(o.OAuthError):
            _discover({**BASE, "code_challenge_methods_supported": methods})


def test_extra_params_separator_reserved_refused():
    for key in ["code challenge", "code-challenge", "code.challenge",
                "code\u00a0challenge", "code__challenge",
                "code challenge method", "state ", " prompt"]:
        if key.strip() == "prompt":
            continue
        assert extra_params_judged({key: "evil"}) is None, key
    assert extra_params_judged({"prompt": "consent"}) == {
        "prompt": "consent"}
    assert extra_params_judged({"login-hint": "a"}) == {"login-hint": "a"}


def test_authorize_url_existing_reserved_query_refused():
    ch = code_challenge_s256(generate_code_verifier())
    for url in [
            "https://idp.example/auth?code_challenge=evil"
            "&code_challenge_method=plain",
            "https://idp.example/auth?state=evil",
            "https://idp.example/auth?%63ode_challenge=evil",
            "https://idp.example/auth?CODE_CHALLENGE=evil",
            "https://idp.example/auth?code-challenge=evil",
            "https://idp.example/auth?prompt=consent&state=evil"]:
        with pytest.raises(o.OAuthError):
            o.build_authorization_url(
                custom=_cfg(url), state="s" * 20, code_challenge=ch)
    url = o.build_authorization_url(
        custom=_cfg("https://idp.example/auth?prompt=consent"),
        state="s" * 20, code_challenge=ch)
    assert url.count("code_challenge=") == 1
    assert "prompt=consent" in url


def test_pending_verifier_charset_matches_exchange():
    now = time.time()
    good = generate_code_verifier()
    rec = pending_record_or_none(
        {"verifier": good, "created_at": now}, now)
    assert rec is not None and rec["verifier"] == good
    for bad in ["+" * 43, "A" * 42 + "+", "é" * 43, "A" * 42 + " ",
                "A" * 43 + "\n"]:
        assert verifier_or_none(bad) is None
        assert pending_record_or_none(
            {"verifier": bad, "created_at": now}, now) is None, bad


def test_trailing_newline_verifier_consistency():
    with pytest.raises(ValueError):
        code_challenge_s256("A" * 43 + "\n")
    assert code_challenge_s256("dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk")
