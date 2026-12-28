"""A2A 互联面唯一权威收敛（V5 生态分片 2，2026-12-19）。

三面差分/负测：
1. WS Origin 同源判定归 yarl 唯一权威（src/common/url_parse），
   删 a2a 手写 urlparse netloc 比对；
2. 邀请 token 只存 sha256 摘要（对齐 cross_device 配对码口径），
   明文不落盘、不回吐，存量明文键就地迁移；
3. 账号时区写入归 zoneinfo 判定，坏时区拒写、存量坏值读回落默认。

安全负测：Origin 同源不等于放行（无令牌仍拒，审批/鉴权不绕）、
跨账号设置不串（Space/账号隔离）、凭证不明文。
"""
from __future__ import annotations

import json

import pytest

from src.gateway import a2a


@pytest.fixture()
def state_file(tmp_path, monkeypatch):
    path = tmp_path / "a2a_state.json"
    monkeypatch.setenv("JARVIS_A2A_STATE_FILE", str(path))
    return path


# ---------------------------------------------------------------- Origin
@pytest.mark.parametrize(
    "origin,host",
    [
        ("http://testserver", "testserver"),
        ("http://127.0.0.1:8137", "127.0.0.1:8137"),
        ("http://localhost:80", "localhost"),  # 默认端口显式=隐式
        ("https://localhost", "localhost:443"),
        ("http://LOCALHOST:8137", "localhost:8137"),
        ("http://localhost.:8137", "localhost:8137"),  # 尾点同源
        ("http://[::1]:8137", "[::1]:8137"),
        ("http://xn--mnchen-3ya.example:8137", "münchen.example:8137"),
    ],
)
def test_origin_same_as_host_accepts(origin, host):
    assert a2a._origin_same_as_host(origin, host) is True


@pytest.mark.parametrize(
    "origin,host",
    [
        ("https://evil.example.com", "testserver"),
        ("http://127.0.0.1:9999", "127.0.0.1:8137"),  # 同主机异端口跨站
        ("ftp://127.0.0.1:8137", "127.0.0.1:8137"),  # 旧手写面 scheme 不查可过
        ("ws://127.0.0.1:8137", "127.0.0.1:8137"),
        ("http://user@127.0.0.1:8137", "127.0.0.1:8137"),  # userinfo 伪装
        ("http://127.0.0.1:8137@evil.example.com", "127.0.0.1:8137"),
        ("http://127.0.0.1:8137/path", "127.0.0.1:8137"),  # Origin 无 path
        ("http://127.0.0.1:8137?x=1", "127.0.0.1:8137"),
        ("http://127.0.0.1:8137#frag", "127.0.0.1:8137"),
        ("null", "127.0.0.1:8137"),
        ("//127.0.0.1:8137", "127.0.0.1:8137"),
        ("http://127.1:8137", "127.0.0.1:8137"),  # 非规范 IP 形式
        ("http://2130706433:8137", "127.0.0.1:8137"),
        ("http://127.0.0.1:99999", "127.0.0.1:99999"),  # 坏端口
        ("http://127.0.0.1:8137", ""),  # 无 Host 不放行
        ("http://127.0.0.1:8137", "evil.example.com"),
        ("http://127.0.0.1:8137", "127.0.0.1:8137/path"),
        ("http://127.0.0.1:8137", "user@127.0.0.1:8137"),
    ],
)
def test_origin_same_as_host_rejects(origin, host):
    assert a2a._origin_same_as_host(origin, host) is False


def test_ws_same_origin_without_token_still_refused(monkeypatch):
    """同源只是必要条件：无令牌握手仍拒，鉴权/审批不被 Origin 绕过。"""
    from types import SimpleNamespace

    ws = SimpleNamespace(
        headers={"origin": "http://testserver", "host": "testserver"},
        query_params={},
    )
    assert a2a._ws_viewer(ws) is None


# ---------------------------------------------------------------- 邀请
def test_invite_token_never_stored_or_echoed(state_file):
    created = a2a.create_invite("member1", created_by="owner")
    token = created["token"]
    assert token
    raw = state_file.read_text(encoding="utf-8")
    assert token not in raw  # 凭证不明文落盘
    stored = json.loads(raw)["invites"]
    assert list(stored) == [a2a._invite_digest(token)]
    assert "token" not in next(iter(stored.values()))

    status = a2a.invite_status(token)
    assert status["ok"] is True
    assert "token" not in status["invite"]  # 不二次回吐凭证

    redeemed = a2a.redeem_invite(token)
    assert redeemed["ok"] is True
    assert "token" not in redeemed["invite"]
    # 一次性：再核销/再查都失效，核销不产生账号/批准副作用
    assert a2a.redeem_invite(token)["state"] == "used"
    assert a2a.invite_status(token)["state"] == "used"
    assert a2a.invite_status("wrong-token")["state"] == "not_found"


def test_invite_legacy_plaintext_key_migrates_on_present(state_file):
    # Live expiry: expiry-check-e caps stored invite stamps at
    # 90 days, so a 2999 fixture now reads invalid, not valid.
    from datetime import datetime, timedelta, timezone
    _now = datetime.now(timezone.utc)
    legacy_token = "legacy-plaintext-token"
    state_file.write_text(
        json.dumps(
            {
                "invites": {
                    legacy_token: {
                        "token": legacy_token,
                        "principal": "member1",
                        "role": "viewer",
                        "created_by": "owner",
                        "created_at": _now.isoformat(),
                        "expires_at": (_now + timedelta(days=7)).isoformat(),
                        "used": False,
                        "used_at": None,
                    }
                }
            }
        ),
        encoding="utf-8",
    )
    assert a2a.invite_status(legacy_token)["ok"] is True
    raw = state_file.read_text(encoding="utf-8")
    assert legacy_token not in raw  # 迁移后明文消失
    assert a2a.redeem_invite(legacy_token)["ok"] is True


# ---------------------------------------------------------------- 时区
def test_timezone_write_validated_by_zoneinfo(state_file):
    saved = a2a.set_account_settings("acct-a", timezone="Asia/Shanghai")
    assert saved["timezone"] == "Asia/Shanghai"
    for bad in ("Mars/Olympus", "../etc/passwd", "GMT+25", "not a zone"):
        with pytest.raises(ValueError):
            a2a.set_account_settings("acct-a", timezone=bad)
    # 拒写不污染已存值
    assert a2a.get_account_settings("acct-a")["timezone"] == "Asia/Shanghai"


def test_timezone_legacy_bad_value_falls_back_on_read(state_file):
    state_file.write_text(
        json.dumps({"settings": {"acct-a": {"timezone": "garbage/zone"}}}),
        encoding="utf-8",
    )
    assert a2a.get_account_settings("acct-a")["timezone"] == a2a.DEFAULT_TIMEZONE


def test_settings_do_not_cross_accounts(state_file):
    """跨账号/Space 隔离：A 的时区写入不串到 B。"""
    a2a.set_account_settings("space-a-owner", timezone="Asia/Shanghai")
    assert a2a.get_account_settings("space-b-owner")["timezone"] == (
        a2a.DEFAULT_TIMEZONE
    )
    assert a2a.get_account_settings("space-a-owner")["timezone"] == "Asia/Shanghai"
