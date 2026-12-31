"""pkce-check-d guards: weak verifier / reserved-query cap /
redirect plaintext residual.

Prior pkce first/b/c and oauth a-e not redone. Residual probe:
a predictable verifier ("a"*43, "ab"*22, repeated password)
minted a challenge and passed exchange/pending judgement --
anyone who sees the challenge can guess the verifier, PKCE
void; a reserved query pair placed after 128 filler pairs
escaped authorize_url_has_reserved_query (first-value servers
read the evil code_challenge pair); the connect-face redirect
judgement accepted plaintext http to public/private hosts and
fragment redirect_uris the model-hub face refuses.
"""
import time

import pytest

from src.common.oauth_value import (
    authorize_url_has_reserved_query, pending_record_or_none)
from src.common.pkce import code_challenge_s256, generate_code_verifier
from src.common.pkce_value import (
    authorize_redirect_or_none, verifier_or_none)
from src.model_hub import oauth as o

RFC_VERIFIER = "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"
WEAK = ["a" * 43, "v" * 50, "ab" * 22, "abcd" * 11,
        "0123456789" * 5, "password" * 6,
        "abcdefghijklmnop" * 3]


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


def test_weak_verifier_refused_mint_exchange_pending():
    for weak in WEAK:
        assert verifier_or_none(weak) is None, weak
        with pytest.raises(ValueError):
            code_challenge_s256(weak)
        now = time.time()
        assert pending_record_or_none(
            {"verifier": weak, "created_at": now}, now) is None
    # strong verifiers still pass every face
    assert verifier_or_none(RFC_VERIFIER) == RFC_VERIFIER
    assert code_challenge_s256(RFC_VERIFIER) == \
        "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM"
    generated = generate_code_verifier()
    assert verifier_or_none(generated) == generated
    assert code_challenge_s256(generated)


def test_reserved_query_beyond_128_pairs_refused():
    filler = "&".join(f"k{i}=1" for i in range(128))
    url = ("https://idp.example/auth?" + filler +
           "&code_challenge=evil&code_challenge_method=plain")
    assert authorize_url_has_reserved_query(url) is True
    cfg = o.CustomOAuthConfig(
        name="x", authorization_url=url,
        token_url="https://idp.example/token", client_id="c",
        scopes=["openid"], redirect_uri="https://app.example/cb")
    with pytest.raises(o.OAuthError):
        o.validate_custom_oauth_config(cfg)
    # legitimate long query without reserved keys still passes
    ok = "https://idp.example/auth?" + filler + "&prompt=consent"
    assert authorize_url_has_reserved_query(ok) is False


def test_redirect_plaintext_private_fragment_refused():
    for bad in ["http://example.com/cb", "http://192.168.1.1/cb",
                "http://169.254.169.254/latest",
                "https://example.com/cb#frag",
                "http://127.0.0.1/cb#frag",
                "https://user:pass@example.com/cb"]:
        assert authorize_redirect_or_none(bad) is None, bad
    for good in ["http://127.0.0.1:8765/cb", "http://localhost/cb",
                 "http://[::1]/cb", "https://example.com/cb",
                 "https://127.0.0.1/cb"]:
        assert authorize_redirect_or_none(good) == good, good
