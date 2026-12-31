"""pkce-check guards: PKCE judgement sole authority + wiring.

Authorization URLs must carry a real S256 challenge (never a
garbage/plain verifier), reserved authorize params must not be
smuggled by case variants, and both connection OAuth flows
(ConnectionCenter + ConnectAppsService) must run PKCE S256:
challenge in the authorize URL, verifier only in the token
exchange, never returned, one-time, no downgrade for pending
rows minted before PKCE.
"""
import hashlib
import urllib.parse

import pytest

from src.common.pkce import code_challenge_s256, generate_code_verifier
from src.common.pkce_value import challenge_or_none, verifier_or_none
from src.common.oauth_value import extra_params_judged
from src.model_hub import oauth as o


def cfg(**kw):
    d = dict(
        name="x", authorization_url="https://idp.example/auth",
        token_url="https://idp.example/token", client_id="cid",
        scopes=["openid"], redirect_uri="http://127.0.0.1/cb")
    d.update(kw)
    return o.CustomOAuthConfig(**d)


def _params(url):
    return dict(urllib.parse.parse_qsl(urllib.parse.urlparse(url).query))


def test_verifier_and_challenge_shapes():
    v = generate_code_verifier()
    assert verifier_or_none(v) == v
    ch = code_challenge_s256(v)
    assert challenge_or_none(ch) == ch
    for bad in ["x", v, "A" * 42, "A" * 44, "B" * 43, "A" * 42 + "=",
                "A" * 42 + "+", ["A" * 43], None, 123]:
        assert challenge_or_none(bad) is None, bad
    for bad in ["short", "A" * 42, "A" * 129, "A" * 42 + "+",
                "A" * 43 + "\n", ["A" * 43], None]:
        assert verifier_or_none(bad) is None, bad


def test_authorization_url_refuses_garbage_or_plain_challenge():
    v = generate_code_verifier()
    for bad in ["x", v, "B" * 43]:
        with pytest.raises(o.OAuthError):
            o.build_authorization_url(
                custom=cfg(), state="s" * 20, code_challenge=bad)
    url = o.build_authorization_url(
        custom=cfg(), state="s" * 20,
        code_challenge=code_challenge_s256(v))
    p = _params(url)
    assert p["code_challenge"] == code_challenge_s256(v)
    assert p["code_challenge_method"] == "S256"
    assert v not in url


def test_reserved_params_case_variants_refused():
    assert extra_params_judged({"Code_Challenge": "evil"}) is None
    assert extra_params_judged(
        {"CODE_CHALLENGE_METHOD": "plain"}) is None
    assert extra_params_judged({"State": "evil"}) is None
    assert extra_params_judged({"prompt": "consent"}) == {
        "prompt": "consent"}


def test_connection_center_oauth_runs_pkce(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_GITHUB_OAUTH_CLIENT_ID", "cid")
    monkeypatch.setenv("JARVIS_GITHUB_OAUTH_CLIENT_SECRET", "sec")
    from src.integrations.connection_center import (
        ConnectionCenter, InMemoryCredentialVault)
    center = ConnectionCenter(
        path=str(tmp_path / "cc.db"), vault=InMemoryCredentialVault())
    start = center.begin_oauth(
        "github", redirect_uri="http://127.0.0.1/cb")
    p = _params(start["authorize_url"])
    assert challenge_or_none(p.get("code_challenge")) is not None
    assert p.get("code_challenge_method") == "S256"
    seen = {}

    def exch(payload):
        seen.update(payload)
        return {"access_token": "tok", "scope": "repo"}

    entry = center.handle_oauth_callback(
        "github", code="c", state=start["state"], token_exchange=exch)
    assert entry["status"] == "connected"
    verifier = seen.get("code_verifier")
    assert verifier_or_none(verifier) == verifier
    assert code_challenge_s256(verifier) == p["code_challenge"]
    assert verifier not in start["authorize_url"]
    assert verifier not in str(start)


def test_connect_apps_oauth_runs_pkce(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_GITHUB_OAUTH_CLIENT_ID", "cid")
    monkeypatch.setenv("JARVIS_GITHUB_OAUTH_CLIENT_SECRET", "sec")
    from src.integrations.connection_center import (
        ConnectionCenter, InMemoryCredentialVault)
    from src.integrations.connect_apps import ConnectAppsService
    vault = InMemoryCredentialVault()
    center = ConnectionCenter(path=str(tmp_path / "cc.db"), vault=vault)
    svc = ConnectAppsService(
        center, space_validator=lambda meta, owners=None: None,
        agent_in_space=lambda a, s: True,
        upstream_verifier=lambda sid, key: True)
    account = svc.create_account(
        "github", label="gh", owner_principal="hughes")
    start = svc.begin_oauth(
        account["account_id"], redirect_uri="http://127.0.0.1/cb")
    p = _params(start["authorize_url"])
    assert challenge_or_none(p.get("code_challenge")) is not None
    assert p.get("code_challenge_method") == "S256"
    # verifier never in DB plaintext, never returned
    raw = (tmp_path / "cc.db").read_bytes()
    seen = {}

    def exch(payload):
        seen.update(payload)
        return {"access_token": "tok", "scope": "repo"}

    done = svc.handle_oauth_callback(
        "github", code="c", state=start["state"], token_exchange=exch)
    assert done["status"] == "connected"
    verifier = seen.get("code_verifier")
    assert verifier_or_none(verifier) == verifier
    assert code_challenge_s256(verifier) == p["code_challenge"]
    assert verifier.encode() not in raw
    assert verifier not in str(start)
    # one-time: vault verifier consumed
    state_hash = hashlib.sha256(start["state"].encode()).hexdigest()
    assert vault.get(f"connctr/oauth-pkce/{state_hash}") is None


def test_connect_apps_old_pending_without_verifier_refused(
        tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_GITHUB_OAUTH_CLIENT_ID", "cid")
    from src.integrations.connection_center import (
        ConnectionCenter, InMemoryCredentialVault, OAuthStateError)
    from src.integrations.connect_apps import ConnectAppsService
    import json
    import sqlite3
    import time
    center = ConnectionCenter(
        path=str(tmp_path / "cc.db"), vault=InMemoryCredentialVault())
    svc = ConnectAppsService(
        center, space_validator=lambda meta, owners=None: None,
        agent_in_space=lambda a, s: True,
        upstream_verifier=lambda sid, key: True)
    account = svc.create_account(
        "github", label="gh", owner_principal="hughes")
    state = "old-state"
    with sqlite3.connect(str(tmp_path / "cc.db")) as c:
        c.execute(
            "INSERT INTO connection_oauth_pending(state_hash,account_id,"
            "service_id,redirect_uri,scopes,expires_at,created_at)"
            " VALUES(?,?,?,?,?,?,?)",
            (hashlib.sha256(state.encode()).hexdigest(),
             account["account_id"], "github", "http://127.0.0.1/cb",
             json.dumps(["repo"]), time.time() + 600, time.time()))
    called = []
    with pytest.raises(OAuthStateError):
        svc.handle_oauth_callback(
            "github", code="c", state=state,
            token_exchange=lambda p: called.append(p) or {
                "access_token": "tok"})
    assert called == []
