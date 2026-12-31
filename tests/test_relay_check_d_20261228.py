"""relay-check-d 2026-12-28 守卫（探针先实证，残留面）。

首批+b+c 已判定面未重做。本批：设备保留/Windows 别名/
命名空间分隔身份；头名分隔符影子（x_jarvis_token 等）与
响应内部头族泄漏；展示文本私用/未分配/包围影子字形；
分隔拆分 secret 与 cookie/jwt 敏感键、影子重复键；
-0.0 与巨浮点。登记 docs/RELAY-CHECK-D-20261228.md。
"""
from __future__ import annotations

import math

from src.common import relay_value as r


def test_device_identity_reserved_alias_namespace_refused():
    for bad in ("null", "none", "undefined", "global_legacy",
                "CON", "con.txt", "nul", "COM1", "lpt9.log",
                "alice.", "device.alice", "agent.alice",
                "progra~1"):
        assert r.clean_device_id(bad) is None, bad
        assert r.clean_device_record(
            bad, {"secret": "s3cretvalue"}) is None, bad
    for good in ("console", "auxiliary", "mary-ann", "phone-1"):
        assert r.clean_device_id(good) == good
    # 撤销名单与 Cookie 同判，不留第二入口。
    assert r.revoked_ids_or_empty(
        {"revoked_relay_device_ids": ["CON", "phone-1", "null"]}
    ) == {"phone-1"}
    had, device_id, secret = r.parse_device_cookie(
        ["jarvis_relay_device=CON:secretvalue"],
        "jarvis_relay_device")
    assert had and device_id is None and secret is None


def test_header_separator_shadow_and_response_internal_family():
    for bad in ("x_jarvis_token", "x.jarvis.token",
                "x_jarvis_local_proof", "x-forwarded_for",
                "x_forwarded_for", "x_jarvis_space_id",
                " authorization "):
        assert r.strip_upstream_header(bad), bad
    assert not r.strip_upstream_header("x-jarvis-space-id")
    assert not r.strip_upstream_header("X-Jarvis-Space-Id")
    assert not r.strip_upstream_header("x-custom-header")
    assert not r.strip_upstream_header("x_custom_header")
    # 响应面：内部头族全剥，不只 relay/token 两枚。
    for bad in ("x-jarvis-local-proof", "x-jarvis-signature",
                "x-jarvis-metrics-token", "x_jarvis_token"):
        assert r.strip_response_header(
            bad, "v", relay_cookie_name="jarvis_relay_device"), bad
    assert r.strip_response_header(
        "set-cookie", "Jarvis_Relay_Device=x",
        relay_cookie_name="jarvis_relay_device")
    assert not r.strip_response_header(
        "set-cookie", "other=x",
        relay_cookie_name="jarvis_relay_device")
    assert not r.strip_response_header("x-custom-header", "v")


def test_display_shadow_glyphs_refused():
    for bad in ("Al\ue000ice", "ok\U000e0001", "x\u20d0y",
                "a\u2028b", "\u0301alice"):
        cleaned = r.clean_session(
            {"access_token": "tok123", "display_name": bad})
        assert cleaned["display_name"] is None, repr(bad)
    assert r.clean_health({"status": "ok\ue000"}, 200)[1][
        "status"] is None
    device = r.clean_device_record(
        "phone-1", {"secret": "s3cretvalue", "name": "ph\ue000one"})
    assert device["name"] == "手机"
    for good in ("café", "小明手机"):
        cleaned = r.clean_session(
            {"access_token": "tok123", "display_name": good})
        assert cleaned["display_name"] == good


def test_split_secret_sensitive_and_shadow_duplicate_keys():
    cleaned = r.clean_session({
        "access_token": "tok123",
        "permissions": ["read", "ｒｅａｄ",
                        "s.k-1234567890abcdefghij"],
        "principal": {
            "name": "alice", "ｎａｍｅ": "mallory",
            "cookie": "session=abcdefghij",
            "jwt": "abcdefghij",
            "session_id": "abcdefghij",
            "author": "alice",
        },
    })
    assert cleaned["permissions"] == ["read"]
    assert cleaned["principal"] == {
        "name": "alice", "author": "alice"}


def test_negative_zero_and_giant_float_canonical():
    _status, minimal = r.clean_health(
        {"status": "ok", "timestamp": -0.0}, 200)
    assert minimal["timestamp"] == 0.0
    assert math.copysign(1.0, minimal["timestamp"]) == 1.0
    cleaned = r.clean_session({
        "access_token": "tok123", "expires_at": -0.0,
        "principal": {"balance": -0.0, "huge": 1e308}})
    assert math.copysign(1.0, cleaned["expires_at"]) == 1.0
    assert math.copysign(
        1.0, cleaned["principal"]["balance"]) == 1.0
    assert "huge" not in cleaned["principal"]
