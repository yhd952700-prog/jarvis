"""version-check 续批 c 守卫：版本计数/乐观锁残留面 fail-closed。

前批管产品版/钉版、dataversion 标记、版本比较/声明；本批管
残留的整数版本面：设置/同步乐观锁、org schema_version 文本、
etcd KV version/CAS。垃圾绝不 int() 强转截断放行、存量垃圾
不崩不回吐、未来 schema 不静默跳过迁移。
"""
import json
import sqlite3

import pytest

from src.common.version_value import (
    judged_counter_version, judged_schema_version,
    judged_strict_version_text, judged_version_text,
)
from src.distribution.coordination import (
    CoordinationUnavailableError, _EtcdHttpAdapter,
)
from src.gateway import a2a, org


def test_version_value_evil_subclass_hooks_never_run():
    class Evil(str):
        def strip(self, *args):
            raise RuntimeError("secret-hook")

    class EvilInt(int):
        pass

    assert judged_version_text(Evil("1.2.3")) == "1.2.3"
    assert judged_strict_version_text(Evil("1.2.3")) == "1.2.3"
    assert judged_schema_version(EvilInt(2)) is None
    assert judged_schema_version(2) == 2
    assert judged_counter_version(0) == 0
    assert judged_counter_version("12") is None
    assert judged_counter_version("12", allow_text=True) == 12
    for bad in [True, 1.9, "1.9", " 1", "+1", "01", -1, [1], None,
                10 ** 30, "9" * 40]:
        assert judged_counter_version(bad) is None, bad


def _state(tmp_path, monkeypatch, payload):
    path = tmp_path / "state.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    monkeypatch.setenv("JARVIS_A2A_STATE_FILE", str(path))
    return path


def test_settings_optimistic_lock_garbage_never_truncates(
        tmp_path, monkeypatch):
    _state(tmp_path, monkeypatch,
           {"settings": {"a": {"version": "zzz-secret"}}})
    # 存量垃圾读面不崩不回吐
    assert a2a.get_account_settings("a")["version"] == 0
    for bad in [0.9, True, "0", [0], -1]:
        with pytest.raises((ValueError, a2a.SettingsConflictError)):
            a2a.set_account_settings("b", expected_version=bad)
    # 合法乐观锁照常
    saved = a2a.set_account_settings("b", expected_version=0)
    assert saved["version"] == 1
    with pytest.raises(a2a.SettingsConflictError):
        a2a.set_account_settings("b", expected_version=0)


def test_sync_base_version_garbage_never_silent(tmp_path, monkeypatch):
    _state(tmp_path, monkeypatch, {"sync": {"a": {"version": [1]}}})
    for bad in [0.9, True, "0", [0], -1]:
        with pytest.raises(ValueError):
            a2a.record_sync("x", "d", base_version=bad)
    with pytest.raises(ValueError):
        a2a.record_sync("a", "d", base_version=0)
    ok = a2a.record_sync("x", "d", base_version=0)
    assert ok["version"] == 1 and ok["conflict"] is None


def test_org_schema_version_future_or_garbage_never_skips():
    for val in ["999999", " 2 ", "+2", "2\n", "1.9", "zzz"]:
        con = sqlite3.connect(":memory:")
        con.row_factory = sqlite3.Row
        con.execute(
            "CREATE TABLE org_meta (key TEXT PRIMARY KEY, "
            "value TEXT NOT NULL)")
        con.execute(
            "INSERT INTO org_meta VALUES('schema_version', ?)", (val,))
        with pytest.raises(ValueError):
            org._ensure_schema(con)
    # 合法当前版照常（表已在时不重跑 ALTER）
    con = sqlite3.connect(":memory:")
    con.row_factory = sqlite3.Row
    org._ensure_schema(con)
    org._ensure_schema(con)
    row = con.execute(
        "SELECT value FROM org_meta WHERE key='schema_version'"
    ).fetchone()
    assert row[0] == "3"


def test_etcd_version_and_cas_garbage_fail_closed():
    obj = object.__new__(_EtcdHttpAdapter)
    obj._post = lambda path, payload: {"kvs": [{"key": "aw==", "version": "12"}]}
    assert obj.version("k") == 12
    obj._post = lambda path, payload: {"kvs": []}
    assert obj.version("k") == 0
    for payload in [{"kvs": [{"version": "zzz-secret"}]},
                    {"kvs": [{"version": True}]},
                    {"kvs": [{"version": -5}]},
                    {"kvs": [{"version": 1.9}]},
                    {"kvs": "x"}, {"kvs": [123]}]:
        obj._post = lambda path, body, p=payload: p
        with pytest.raises(CoordinationUnavailableError) as caught:
            obj.version("k")
        assert "zzz-secret" not in str(caught.value)
    sent = []
    obj._post = lambda path, body: sent.append(body) or {
        "succeeded": True}
    assert obj.cas_version("k", 3, b"v") is True
    assert sent[0]["compare"][0]["version"] == "3"
    for bad in [True, 1.9, "1", -1, None, 10 ** 30]:
        with pytest.raises(CoordinationUnavailableError):
            obj.cas_version("k", bad, b"v")
    assert len(sent) == 1
    # succeeded 假值串不读成功
    obj._post = lambda path, body: {"succeeded": "false"}
    with pytest.raises(CoordinationUnavailableError):
        obj.cas_version("k", 3, b"v")
