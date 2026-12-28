"""key-check-c guard: key-limit store write/read shapes fail closed."""
import sqlite3

import pytest

from src.ai.key_limits import KeyLimitStore


@pytest.fixture()
def store(tmp_path, monkeypatch):
    monkeypatch.setenv("AUDIT_DB_PATH", str(tmp_path / "audit.db"))
    return KeyLimitStore(str(tmp_path / "k.db"))


class EvilStr(str):
    def __str__(self):
        raise RuntimeError("SECRET-evil")


class EvilEq(str):
    def __eq__(self, other):
        return True

    def __hash__(self):
        return hash("active")


class EvilFloat(float):
    def __float__(self):
        raise RuntimeError("SECRET-cap")


def test_container_and_evil_config_id_never_stored(store):
    with pytest.raises(ValueError):
        store.set_limits({"api_key": "SECRET1"}, spend_cap=5)
    with pytest.raises(ValueError):
        store.set_limits("a\nb" + "x" * 5000, spend_cap=1)
    assert store.get({"api_key": "SECRET1"}) is None
    assert store.get(EvilStr("x")) is None
    assert store.get("cfg") is None


def test_reason_and_status_shapes(store):
    with pytest.raises(ValueError):
        store.set_status("cfg1", "revoked", reason={"api_key": "SECRET3"})
    with pytest.raises(ValueError):
        store.set_status("cfg1", "active", reason="y" * 100000)
    with pytest.raises(ValueError):
        store.set_status("cfg2", EvilEq("bogus"))
    row = store.set_status("cfg1", "revoked", reason="compromised")
    assert row["status"] == "revoked"
    assert row["status_reason"] == "compromised"


def test_allowed_models_bounded_exact(store):
    with pytest.raises(ValueError):
        store.set_limits("cfg3", allowed_models=["m\n" + "z" * 5000])
    with pytest.raises(ValueError):
        store.set_limits(
            "cfg3", allowed_models=["m%d" % i for i in range(5000)])
    with pytest.raises(ValueError):
        store.set_limits("cfg3", allowed_models=[EvilStr("m")])
    row = store.set_limits("cfg3", allowed_models=["gpt-x", "gpt-x"])
    assert row["allowed_models"] == ["gpt-x"]


def test_cap_period_evil_hooks_not_run(store):
    with pytest.raises(ValueError):
        store.set_limits("cfg4", spend_cap=EvilFloat(1))
    with pytest.raises(ValueError):
        store.set_limits("cfg4", period_days=EvilStr("30"))
    row = store.set_limits("cfg4", spend_cap="12.5", period_days="30")
    assert row["spend_cap"] == 12.5 and row["period_days"] == 30


def test_legacy_uri_path_and_garbage_rows(tmp_path, monkeypatch):
    monkeypatch.setenv("AUDIT_DB_PATH", str(tmp_path / "audit.db"))
    legacy = tmp_path / "leg?mode=rwc.db"
    conn = sqlite3.connect(str(legacy))
    conn.execute(
        "CREATE TABLE key_limits (config_id TEXT, allowed_models TEXT,"
        " period_days INT, spend_cap REAL, status TEXT,"
        " status_reason TEXT, updated_at TEXT, updated_by TEXT)")
    conn.execute("INSERT INTO key_limits VALUES (?,?,?,?,?,?,?,?)",
                 ("leg1", None, 30, None, "revoked", "r", "", ""))
    conn.execute("INSERT INTO key_limits VALUES (?,?,?,?,?,?,?,?)",
                 ("leg2", "{bad", 30, None, "active", "", "", ""))
    conn.execute("INSERT INTO key_limits VALUES (?,?,?,?,?,?,?,?)",
                 ("leg3", None, 30, None, "bogus", "", "", ""))
    conn.commit()
    conn.close()
    monkeypatch.setenv("JARVIS_KEY_LIMITS_LEGACY_DB", str(legacy))
    store = KeyLimitStore(str(tmp_path / "k2.db"))
    assert store.get("leg1")["status"] == "revoked"
    assert store.get("leg2") is None
    assert store.get("leg3") is None


def test_blob_row_reads_invalid_not_secret(store, tmp_path):
    store.set_limits("cfgblob", spend_cap=1)
    conn = sqlite3.connect(str(tmp_path / "k.db"))
    conn.execute(
        "UPDATE key_limits SET status_reason=? WHERE config_id=?",
        (sqlite3.Binary(b"SECRET5"), "cfgblob"))
    conn.commit()
    conn.close()
    row = store.get("cfgblob")
    assert row["invalid"] is True
    assert "SECRET5" not in repr(row)
