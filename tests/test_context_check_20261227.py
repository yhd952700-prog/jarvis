"""context-check 2026-12-27 guards: request origin + personal profile."""
import sqlite3

import pytest

from src.ai.personal_context import PersonalContextManager, Preference, UserProfile
from src.common.request_context import (
    RequestOrigin, current_origin, mask_ip, origin_details, reset_origin,
    set_origin,
)


class _Kernel:
    def store(self, **kw):
        pass


@pytest.fixture()
def manager(tmp_path):
    return PersonalContextManager(
        db_path=str(tmp_path / "p.db"), memory_kernel=_Kernel())


def test_mask_ip_only_true_ipv4():
    assert mask_ip("192.168.1.23") == "192.168.1.*"
    for bad in ["999.999.999.999", "a.b.c.d", "1.2.3.-4", "1.2.3",
                "::1", {"x": "SECRET"}, 123, None, ""]:
        assert mask_ip(bad) == ""


def test_origin_garbage_never_rides_audit():
    token = set_origin(RequestOrigin(
        channel="evil", device_id={"api_key": "SECRET"},
        remote_ip="999.1.1.1"))
    try:
        details = origin_details()
        assert details == {"source_channel": "local"}
        assert current_origin().channel == "local"
        assert current_origin().is_lan is False
    finally:
        reset_origin(token)
    token = set_origin("garbage")
    try:
        assert origin_details() == {"source_channel": "local"}
    finally:
        reset_origin(token)
    reset_origin("garbage-token")  # must not crash
    token = set_origin(RequestOrigin(
        channel="lan", device_id="dev-1", remote_ip="10.0.0.9"))
    try:
        assert origin_details() == {
            "source_channel": "lan", "source_device": "dev-1",
            "source_ip": "10.0.0.*"}
        assert current_origin().is_lan is True
    finally:
        reset_origin(token)


def test_personal_writes_judge_shapes(manager):
    for args in [({"x": "SECRET"}, "k", "v"), ("u", {"k": "SECRET"}, "v"),
                 ("", "k", "v"), ("u", "", "v"), ("u", "k" * 500, "v")]:
        with pytest.raises(ValueError):
            manager.set_preference(*args)
    pref = manager.set_preference("u", "k", {"api_key": "SECRET", "lang": "zh"})
    assert "SECRET" not in repr(pref.value)
    assert manager.get_preference("u", "k").value == {"lang": "zh"}
    manager.set_preference("u", "big", "x" * 100000)
    assert len(manager.get_preference("u", "big").value) <= 2000
    with pytest.raises(ValueError):
        manager.add_interest("u", {"x": "SECRET"})
    with pytest.raises(ValueError):
        manager.add_interest("u", "")
    manager.add_interest("u", "y" * 100000)
    assert all(len(i) <= 512 for i in manager.get_profile("u").interests)
    with pytest.raises(ValueError):
        manager.add_relationship("u", {"x": 1}, "friend")
    with pytest.raises(ValueError):
        manager.set_display_name("u", {"x": "SECRET"})


def test_personal_bad_rows_skip_not_crash(manager, tmp_path):
    manager.set_preference("bad", "good", "zh")
    conn = sqlite3.connect(str(tmp_path / "p.db"))
    conn.execute("INSERT OR REPLACE INTO profile_preferences "
                 "VALUES ('bad','k','not-json',0.5,'x',1)")
    conn.execute("INSERT OR REPLACE INTO profile_facts "
                 "VALUES ('bad','k','{bad','x',1)")
    conn.execute("INSERT OR REPLACE INTO profile_meta "
                 "VALUES ('bad','display_name','{bad')")
    conn.commit()
    conn.close()
    assert set(manager.get_all_preferences("bad")) == {"good"}
    assert manager.get_facts("bad") == {}
    assert manager.get_profile("bad").display_name is None
    assert "zh" in manager.summarize("bad")


def test_summarize_suggest_judge_limits_and_render(manager):
    manager.record_fact("u", "stack", {"api_key": "SECRET", "lang": "python"})
    manager.set_preference("u", "language", "Chinese")
    summary = manager.summarize("u", max_items="8")
    assert "SECRET" not in summary and "python" in summary
    assert "SECRET" not in manager.summarize("u", max_items=-1)
    assert manager.suggest_context("u", {"x": 1}) == []
    assert manager.suggest_context("u", "") == []
    assert manager.suggest_context("u", "Chinese", limit="5")
    assert manager.suggest_context("u", "Chinese", limit=-1) == []


def test_profile_dataclass_tampered_to_dict():
    pref = Preference(key={"x": "SECRET"}, value={"api_key": "SECRET"},
                      source={"y": 1}, updated_at=float("nan"),
                      kernel_synced="false")
    out = pref.to_dict()
    assert "SECRET" not in repr(out)
    assert out["kernel_synced"] is False
    prof = UserProfile(principal_id={"x": "SECRET"}, display_name={"y": 1},
                       preferences="abc", facts=["x"], interests="abc",
                       relationships=["x"], created_at=float("inf"))
    out = prof.to_dict()
    assert "SECRET" not in repr(out)
    assert out["preferences"] == {} and out["interests"] == []
