"""keyring-check 守卫：OS 钥匙串残留形状 fail-closed（20261226）。

vault-check-c 已覆盖 priority NaN/后端名/storage_dir 容器/KEK 字符串/
条目非文本。本批残留：路径形状崩面、后端属性爆炸/假可用、删除假成功、
store 覆盖既有条目、条目非规范形。
"""
from __future__ import annotations

import base64
import os
import sys
import types

import pytest

from src.common import os_keyring


class Store:
    priority = 5
    name = "Fake"

    def __init__(self):
        self.d = {}

    def get_password(self, s, u):
        return self.d.get((s, u))

    def set_password(self, s, u, v):
        self.d[(s, u)] = v

    def delete_password(self, s, u):
        self.d.pop((s, u), None)


@pytest.fixture
def store(monkeypatch):
    st = Store()
    monkeypatch.setattr(os_keyring, "_backend", lambda: st)
    monkeypatch.delenv("JARVIS_OS_KEYRING", raising=False)
    return st


def test_username_garbage_shapes_fail_closed(store):
    class PL(os.PathLike):
        def __init__(self, v):
            self.v = v

        def __fspath__(self):
            return self.v

    class PLRaise(os.PathLike):
        def __fspath__(self):
            raise RuntimeError("boom")

    for bad in (PL(b"/tmp/x"), PL(123), PLRaise(), "/tmp/x\x00y",
                "/tmp/\udcff", "", "   ", None, 123, ["/tmp"]):
        assert os_keyring.load_kek(bad) is None
        assert os_keyring.store_kek(bad, b"A" * 32) is False
        assert os_keyring.delete_kek(bad) is False
    # 合法 PathLike 照常
    assert os_keyring.store_kek(PL("/tmp/keyring-check-dir"), b"A" * 32)
    assert os_keyring.load_kek("/tmp/keyring-check-dir") == b"A" * 32


def test_backend_explosions_and_fake_available(monkeypatch):
    monkeypatch.delenv("JARVIS_OS_KEYRING", raising=False)

    def install(obj):
        fake = types.ModuleType("keyring")
        fake.get_keyring = lambda: obj
        monkeypatch.setitem(sys.modules, "keyring", fake)

    class PrioRaise:
        @property
        def priority(self):
            raise RuntimeError("prio")

    class NoMethods:
        priority = 5
        name = "Fake"

    class NonCallable(Store):
        get_password = "nope"

    for obj in (PrioRaise(), NoMethods(), NonCallable(), None, 123):
        install(obj)
        assert os_keyring._backend() is None
        status = os_keyring.os_keyring_status()
        assert status["available"] is False
        assert os_keyring.load_kek("/tmp/x") is None

    class NameRaise(Store):
        @property
        def name(self):
            raise RuntimeError("name-secret")

    install(NameRaise())
    status = os_keyring.os_keyring_status()  # 不崩、名回落
    assert status["available"] is True
    assert "name-secret" not in str(status)


def test_delete_verifies_absence(store):
    kek = b"A" * 32
    assert os_keyring.delete_kek("/tmp/x") is False  # 不存在亦 False
    assert os_keyring.store_kek("/tmp/x", kek)
    assert os_keyring.delete_kek("/tmp/x") is True
    assert os_keyring.load_kek("/tmp/x") is None

    class NoopDelete(Store):
        def delete_password(self, s, u):
            pass

    noop = NoopDelete()
    noop.d = dict(store.d)
    assert os_keyring.store_kek("/tmp/y", kek)
    noop.d = dict(store.d)
    import unittest.mock as mock
    with mock.patch.object(os_keyring, "_backend", lambda: noop):
        assert os_keyring.delete_kek("/tmp/y") is False  # 假成功拒绝
        assert os_keyring.load_kek("/tmp/y") == kek
    # 损坏条目可删并验证消失
    store.d[("jarvis-secret-store", os_keyring._username("/tmp/z"))] = "junk"
    assert os_keyring.delete_kek("/tmp/z") is True


def test_store_refuses_overwrite_existing(store):
    kek, other = b"A" * 32, b"B" * 32
    assert os_keyring.store_kek("/tmp/x", kek)
    assert os_keyring.store_kek("/tmp/x", kek) is True  # 同值幂等
    assert os_keyring.store_kek("/tmp/x", other) is False  # 不覆盖
    assert os_keyring.load_kek("/tmp/x") == kek
    # 损坏条目在位也不静默覆盖（先删再写）
    store.d[("jarvis-secret-store", os_keyring._username("/tmp/y"))] = "junk"
    assert os_keyring.store_kek("/tmp/y", kek) is False
    assert os_keyring.delete_kek("/tmp/y") is True
    assert os_keyring.store_kek("/tmp/y", kek) is True


def test_entry_canonical_only(store):
    kek = b"A" * 32
    good = base64.b64encode(kek).decode()
    user = os_keyring._username("/tmp/x")
    for bad in (good[:10] + "\n" + good[10:], good.rstrip("="), good + "=",
                good[:-2] + "R=", "A" * 100000, good.encode(), 12345):
        store.d[("jarvis-secret-store", user)] = bad
        assert os_keyring.load_kek("/tmp/x") is None, repr(bad)[:40]
    store.d[("jarvis-secret-store", user)] = " " + good + " "
    assert os_keyring.load_kek("/tmp/x") == kek
