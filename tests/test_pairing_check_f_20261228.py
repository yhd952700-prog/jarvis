"""pairing-check 续批 f 2026-12-28 守卫：配对残留面。

首批/b/d、device、code-c/d 已判定不重做；本批查 principal
同义词/非 ASCII 命名空间与标注第二身份照骑公开行与注册表、
peer_url 包裹/命名空间/leet 段照骑且普通段误拒、裸邮箱
peer/device 名与 source 被拒。登记 docs/PAIRING-CHECK-20261226.md
续批 f 节。
"""
from __future__ import annotations

import pytest

from src.common import pairing_value as pv
from src.gateway import device_registry as dr

NOW = 1_800_000_000.0
STRONG = "kX9$mQ2!vR7#zL4&wP8"


def test_principal_second_identity_refused_bare_email_keeps():
    for bad in ("account:alice", "person:alice", "worker:alice",
                "4ccount:alice", "human密alice", "worker😀alice",
                "nu11", "n0ne", "undef1ned", "gl0bal_legacy",
                "bank_account-123456789", "pin code 1234",
                "my pin is 1234", "magic.link.abc123",
                "magic/link/abc123", "credit sc0re 750",
                "magic_1ink abc123"):
        assert pv.principal_or_none(bad) is None, bad
        pub = pv.clean_public_device(
            {"device_id": "dev-aaaa1111", "principal": bad})
        assert pub["principal"] == "", bad
    for good in ("alice", "café", "Alice Smith", "alice@example.com",
                 "read:docs", "llama3:8b", "key1"):
        assert pv.principal_or_none(good) == good
    # Fullwidth stored principal is the same person (d contract).
    assert pv.principal_or_none("ａｌｉｃｅ") == "alice"
    data = {"devices": []}
    with pytest.raises(ValueError):
        dr.register_relay_device(
            data, relay_device_id="relay-1111", name="x",
            principal="account:alice", now=NOW)
    with pytest.raises(ValueError):
        dr.bind_pairing_claim(
            {"devices": []}, relay_device_id="relay-1111",
            principal="bank_account-123456789", name="x",
            secret_hash="b" * 64, now=NOW)


def test_peer_url_shadow_segment_refused_ordinary_keeps():
    for seg in ("【alice】", "human密alice", "nu11", "gl0bal_legacy",
                "account:alice", "bank_account-123456789",
                "magic.link.abc123"):
        with pytest.raises(ValueError):
            pv.peer_url_or_raise(f"https://peer.example/{seg}")
    for seg in ("password-manager", "token-count", "docs/guide",
                "café", "mary-ann", "null", "account-alice",
                "alice密bob", "bank-account-explained"):
        url = f"https://peer.example/{seg}"
        assert pv.peer_url_or_raise(url) == url


def test_bare_email_name_source_keep():
    assert pv.peer_name_or_raise("alice@example.com") \
        == "alice@example.com"
    assert pv.device_name_or_default("alice@example.com") \
        == "alice@example.com"
    pub = pv.clean_public_device({
        "device_id": "dev-aaaa1111", "name": "alice@example.com",
        "principal": "alice@example.com",
        "source": "alice@example.com"})
    assert pub["name"] == "alice@example.com"
    assert pub["principal"] == "alice@example.com"
    assert pub["source"] == "alice@example.com"
    # Labelled email still refuses.
    with pytest.raises(ValueError):
        pv.peer_name_or_raise("magic_link-alice@example.com")
