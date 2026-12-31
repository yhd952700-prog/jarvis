"""integration-check-b 守卫：connection_center 残留形状 fail-closed。"""
import json

import pytest

import src.integrations.connection_center as cc
from src.integrations.connection_center import (
    BotNotVisibleError, ConnectionCenter, InMemoryCredentialVault,
    OAuthStateError, oauth_available, vault_id_for,
)


@pytest.fixture()
def center(tmp_path):
    return ConnectionCenter(
        path=str(tmp_path / "cc.db"), vault=InMemoryCredentialVault())


def test_service_id_shapes(center):
    assert oauth_available(["github"]) is False
    assert vault_id_for(["s3cr3t"]) == "connctr/invalid"
    assert len(vault_id_for("x" * 100000)) < 300
    assert center.get(["github"]) is None
    with pytest.raises(ValueError):
        center.upsert_connected(["github"], scopes=[],
                                credential_ref="connctr/github")
    with pytest.raises(ValueError):
        center.ensure_entry("bad id with spaces")
    assert center.audit_log(["github"]) == []


def test_upsert_and_visible_shapes(center):
    with pytest.raises(ValueError):
        center.upsert_connected("github", scopes="repo",
                                credential_ref="connctr/github")
    with pytest.raises(ValueError):
        center.upsert_connected("github", scopes=[],
                                credential_ref=["s3cr3t"])
    with pytest.raises(ValueError):
        center.upsert_connected("github", scopes=[],
                                credential_ref="connctr/github",
                                status="connected-ish")
    entry = center.upsert_connected(
        "github", scopes=["repo", "repo"], credential_ref="connctr/github",
        visible_bots=["bot-1"])
    assert entry["scopes"] == ["repo"]
    with pytest.raises(ValueError):
        center.set_visible_bots("github", "bot-9")
    with pytest.raises(ValueError):
        center.set_visible_bots("github", [["s3cr3t"]])
    # 篡改 visible_bots 为 JSON 字符串：子串不再冒充名单成员
    with center._conn() as conn:
        conn.execute(
            "UPDATE connections SET visible_bots=? WHERE service_id='github'",
            (json.dumps("bot-1"),))
    assert center.get("github")["visible_bots"] == []
    with pytest.raises(BotNotVisibleError):
        center.assert_bot_can_use("github", "bot")
    with pytest.raises(BotNotVisibleError) as exc:
        center.assert_bot_can_use("github", ["s3cr3t"])
    assert "s3cr3t" not in str(exc.value)


def test_tampered_row_read_face(center):
    center.upsert_connected("github", scopes=["repo"],
                            credential_ref="connctr/github",
                            visible_bots=["bot-1"])
    with center._conn() as conn:
        conn.execute(
            "UPDATE connections SET scopes='not-json',"
            " visible_bots=?, status='bogus', connected_at='inf-text',"
            " last_used=-5, display_name=?, auth_method=?,"
            " credential_ref=?, updated_at='junk'"
            " WHERE service_id='github'",
            (json.dumps([["s3cr3t"], "bot-1"]), "x" * 5000,
             "oauth\nforged", "bad ref with spaces"))
    entry = center.get("github")
    assert entry["scopes"] == []
    assert entry["visible_bots"] == ["bot-1"]
    assert entry["status"] == "invalid"
    assert entry["verified"] is False
    assert entry["connected_at"] is None
    assert entry["last_used"] is None
    assert len(entry["display_name"]) <= 128
    assert entry["credential_ref"] is None
    assert center.list()[0]["service_id"] == "github"
    with center._conn() as conn:
        conn.execute(
            "UPDATE connections SET env_fallback_revoked='false'"
            " WHERE service_id='github'")
    assert center.is_env_fallback_revoked("github") is False


def test_audit_shapes(center):
    center.record_audit("github", "probe", actor=["s3cr3t"],
                        detail="token=s3cr3t " + "y" * 5000)
    row = center.audit_log("github")[-1]
    assert "s3cr3t" not in row["actor"]
    assert "s3cr3t" not in row["detail"]
    assert len(row["detail"]) <= 500


def test_token_shapes(center):
    center.upsert_connected("github", scopes=[],
                            credential_ref="connctr/github",
                            visible_bots=["bot-1"])
    center.vault.set("connctr/github", json.dumps(
        {"access_token": ["s3cr3t"], "expires_at": 9999999999}))
    assert center.access_token_for_bot("github", "bot-1") is None
    with pytest.raises(cc.TokenRefreshError):
        center.valid_access_token("github")
    center.vault.set("connctr/github", json.dumps(
        {"access_token": "old", "refresh_token": ["s3cr3t"],
         "expires_at": 1}))
    with pytest.raises(cc.TokenRefreshError):
        center.valid_access_token(
            "github", token_exchange=lambda p: {"access_token": "new"})
    center.vault.set("connctr/github", json.dumps(
        {"access_token": "old", "refresh_token": "r1", "expires_at": 1}))
    with pytest.raises(cc.TokenRefreshError):
        center.valid_access_token(
            "github",
            token_exchange=lambda p: {"access_token": ["s3cr3t"]})
    assert "s3cr3t" not in (center.vault.get("connctr/github") or "")


def test_oauth_shapes(center, monkeypatch):
    monkeypatch.setattr(cc, "generate_code_verifier", lambda: "v" * 64)
    monkeypatch.setattr(cc, "code_challenge_s256", lambda v: "ch")
    monkeypatch.setenv("JARVIS_GITHUB_OAUTH_CLIENT_ID", "cid")
    with pytest.raises(ValueError):
        center.begin_oauth("github", redirect_uri="https://x.example/cb",
                           scopes="repo")
    with pytest.raises(ValueError):
        center.begin_oauth("github", redirect_uri=["https://x"])
    with pytest.raises(ValueError):
        center.begin_oauth("github", redirect_uri="https://x.example/cb",
                           client_id=["cid"])
    start = center.begin_oauth("github",
                               redirect_uri="https://x.example/cb",
                               state_ttl=float("inf"))
    pending = center._states[start["state"]]
    assert pending["expires"] - pending.get("created", 0) < 10 ** 12
    import time
    assert pending["expires"] <= time.time() + 3600
    with pytest.raises(OAuthStateError):
        center.handle_oauth_callback("github", code="c", state=["s"])
    monkeypatch.setattr("src.common.expiry.epoch_expired",
                        lambda v, now=None: False)
    with pytest.raises(OAuthStateError):
        center.handle_oauth_callback(
            "github", code=["c"], state=start["state"],
            token_exchange=lambda p: {"access_token": "tok"})
    start = center.begin_oauth("github",
                               redirect_uri="https://x.example/cb")
    with pytest.raises(OAuthStateError):
        center.handle_oauth_callback(
            "github", code="c", state=start["state"],
            token_exchange=lambda p: ["s3cr3t"])
    start = center.begin_oauth("github",
                               redirect_uri="https://x.example/cb")
    with pytest.raises(OAuthStateError):
        center.handle_oauth_callback(
            "github", code="c", state=start["state"],
            token_exchange=lambda p: {"access_token": ["s3cr3t"]})
    assert center.vault.get("connctr/github") is None


def test_connect_validator_shapes(center):
    with pytest.raises(ValueError):
        center.connect_notion(token="ntn_x", validator=lambda t: "false")
    with pytest.raises(ValueError):
        center.connect_notion(token=["s3cr3t"], validator=lambda t: True)
    with pytest.raises(ValueError):
        center.connect_slack(bot_token=["xoxb-s"], signing_secret="s",
                             validator=lambda t: True)
    with pytest.raises(ValueError):
        center.connect_slack(bot_token="xoxb-s", signing_secret=["s"],
                             validator=lambda t: True)
    entry = center.connect_wordpress(
        site_url="https://x.example", username="u", app_password="p",
        validator=lambda *a: "false")
    assert entry["status"] == "saved_unverified"
    center.upsert_connected("slack", scopes=[],
                            credential_ref="connctr/slack",
                            visible_bots=[])
    center.vault.set("connctr/slack", json.dumps(
        {"access_token": ["s3cr3t"], "signing_secret": {"k": "v"}}))
    assert center.slack_credentials() is None
