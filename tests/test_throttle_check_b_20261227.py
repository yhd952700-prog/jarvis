"""throttle-check-b: login throttle stock/garbage shapes fail-closed."""
import time

import pytest


@pytest.fixture()
def auth(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_LOGIN_THROTTLE_DB", str(tmp_path / "t.sqlite3"))
    from src.gateway import auth as a
    a._failures.clear()
    yield a
    a._failures.clear()


def seed(a, key, values):
    conn = a._throttle_connect()
    for v in values:
        conn.execute(
            "INSERT INTO login_failures(principal,failed_at) VALUES(?,?)",
            (key, v))
    conn.commit(); conn.close()


def test_bad_row_does_not_bypass(auth):
    now = time.time()
    seed(auth, "alice", ["garbage", now, now, now, now, now])
    assert len(auth._recent_failures("alice")) == 5
    with pytest.raises(auth.AuthError):
        auth._reserve_login_attempt([("alice", 5)])


def test_future_and_inf_rows_ignored(auth):
    now = time.time()
    seed(auth, "bob", [float("inf"), now + 10**9, now])
    assert auth._recent_failures("bob") == [pytest.approx(now, abs=2)]
    assert auth._reserve_login_attempt([("bob", 5)])


def test_garbage_keys_and_limits(auth):
    assert auth._reserve_login_attempt([("carol", "5")])
    assert auth._reserve_login_attempt([({"secret": 1}, 5), ("dave", True)])
    assert auth.throttle_failure_count({"secret": 1}) == 0
    auth._clear_failures({"secret": 1})
    auth._release_reservation({"secret": 1}, {"x": 1})


def test_throttled_error_garbage(auth):
    err = auth._throttled_error({"secret": 1}, None, {"secret": 1})
    assert "secret" not in str(err.headers)
    assert err.headers["X-RateLimit-Limit"].isdigit()


def test_memory_fallback_garbage_stamps(auth, monkeypatch):
    monkeypatch.setattr(auth, "_throttle_connect",
                        lambda: (_ for _ in ()).throw(OSError("down")))
    auth._failures["erin"] = ["garbage", None, float("inf"), time.time()]
    assert len(auth._recent_failures("erin")) == 1
    assert auth._reserve_login_attempt([("erin", 5)])
