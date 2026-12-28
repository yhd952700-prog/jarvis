"""pkce-check-b guards: residual exact/unbounded/authorize shapes.

Prior pkce-check (verifier/challenge/method shapes, reserved
params, both flows wired S256) and oauth a/b/c not redone.
Residual: evil subclass encode changed the S256 challenge,
giant verifier unbounded counting, verdict garbage crashed,
pkce_value accepted subclasses, ConnectApps begin_oauth rode
bare-string/secret scopes + container/secret redirect/client
into the authorize URL (center face was judged, this was not),
center redirect subclass startswith lie, tampered pending
KeyError crash.
"""

import pytest

from src.common.pkce import code_challenge_s256, generate_code_verifier
from src.common.pkce_value import (
    authorize_redirect_or_none, challenge_or_none, method_or_none,
    verifier_or_none)

SECRET = "sk-" + "A" * 40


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


class EvilStr(str):
    def encode(self, *a, **k):
        return b"X" * 43

    def startswith(self, *a, **k):
        return True


def _svc(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_GITHUB_OAUTH_CLIENT_ID", "cid")
    monkeypatch.setenv("JARVIS_GITHUB_OAUTH_CLIENT_SECRET", "sec")
    from src.integrations.connection_center import (
        ConnectionCenter, InMemoryCredentialVault)
    from src.integrations.connect_apps import ConnectAppsService
    vault = InMemoryCredentialVault()
    center = ConnectionCenter(
        path=str(tmp_path / "cc.db"), vault=vault)
    svc = ConnectAppsService(
        center, space_validator=lambda meta, owners=None: None,
        agent_in_space=lambda a, s: True,
        upstream_verifier=lambda sid, key: True)
    acct = svc.create_account(
        "github", label="gh", owner_principal="hughes")
    return center, svc, acct["account_id"]


def test_pkce_value_exact_and_bounded():
    v = generate_code_verifier()
    assert verifier_or_none(v) == v
    assert verifier_or_none(EvilStr(v)) is None
    assert challenge_or_none(EvilStr("A" * 43)) is None
    assert method_or_none(EvilStr("S256")) is None
    assert verifier_or_none("A" * 100000) is None
    assert authorize_redirect_or_none(
        "http://127.0.0.1/cb") == "http://127.0.0.1/cb"
    for bad in ["javascript:alert(1)", EvilStr("javascript:x"),
                ["http://127.0.0.1/cb"],
                "http://127.0.0.1/cb?k=" + SECRET,
                "http://127.0.0.1/cb\nX: y", "ftp://x/cb", ""]:
        assert authorize_redirect_or_none(bad) is None, bad


def test_s256_evil_subclass_and_giant_and_verdict():
    v = "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"  # pkce-check-d strong fixture
    with pytest.raises(ValueError):
        code_challenge_s256(EvilStr(v))
    with pytest.raises(ValueError):
        code_challenge_s256("A" * 200000)
    assert challenge_or_none(code_challenge_s256(v)) is not None


def test_s256_verdict_garbage_fail_closed(monkeypatch):
    import src.dual_engine.pkce_verifier_judgement as j
    for fake in ["accept", None, {"action": True},
                 {"action": EvilStr("accept")}]:
        monkeypatch.setattr(j, "judge", lambda m, f, fake=fake: fake)
        with pytest.raises(ValueError):
            code_challenge_s256("dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk")


def test_connect_apps_begin_oauth_judged(tmp_path, monkeypatch):
    _center, svc, aid = _svc(tmp_path, monkeypatch)
    ok = svc.begin_oauth(aid, redirect_uri="http://127.0.0.1/cb")
    assert "code_challenge=" in ok["authorize_url"]
    for kw in [dict(scopes="repo"), dict(scopes=[SECRET]),
               dict(scopes=[["x"]]), dict(client_id=["cid"]),
               dict(client_id=SECRET), dict(actor=["x"])]:
        with pytest.raises(ValueError):
            svc.begin_oauth(
                aid, redirect_uri="http://127.0.0.1/cb", **kw)
    for redirect in [["http://127.0.0.1/cb"], "javascript:alert(1)",
                     "http://127.0.0.1/cb?k=" + SECRET]:
        with pytest.raises(ValueError):
            svc.begin_oauth(aid, redirect_uri=redirect)


def test_center_redirect_evil_and_pending_tamper(
        tmp_path, monkeypatch):
    center, _svc2, _aid = _svc(tmp_path, monkeypatch)
    with pytest.raises(ValueError):
        center.begin_oauth(
            "github", redirect_uri=EvilStr("javascript:x"))
    with pytest.raises(ValueError):
        center.begin_oauth(
            "github", redirect_uri="http://127.0.0.1/cb",
            client_id=SECRET)
    start = center.begin_oauth(
        "github", redirect_uri="http://127.0.0.1/cb")
    center._states[start["state"]] = {"service_id": "github"}
    from src.integrations.connection_center import OAuthStateError
    with pytest.raises(OAuthStateError):
        center.handle_oauth_callback(
            "github", code="c", state=start["state"],
            token_exchange=lambda p: {"access_token": "t"})


def test_connect_callback_garbage_and_tampered_scopes(
        tmp_path, monkeypatch):
    _center, svc, aid = _svc(tmp_path, monkeypatch)
    from src.integrations.connection_center import OAuthStateError
    for code, state in [(["c"], "s"), ("c", ["s"]),
                        ("c", EvilStr("s"))]:
        with pytest.raises(OAuthStateError):
            svc.handle_oauth_callback(
                "github", code=code, state=state,
                token_exchange=lambda p: {"access_token": "t"})
    start = svc.begin_oauth(aid, redirect_uri="http://127.0.0.1/cb")
    import sqlite3
    with sqlite3.connect(str(tmp_path / "cc.db")) as c:
        c.execute(
            "UPDATE connection_oauth_pending SET scopes=?",
            ("not-json{{{",))
    done = svc.handle_oauth_callback(
        "github", code="c", state=start["state"],
        token_exchange=lambda p: {"access_token": "t"})
    assert done["status"] == "connected"
