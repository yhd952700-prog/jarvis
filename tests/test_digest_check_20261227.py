"""Digest-check guards: garbage rows never crash/kill a digest,
disabled-as-string never notifies, package digest garbage never rides."""
from src.gateway.skill_share import _package_digest
from src.tasks.routines import build_daily_digest_text, send_missed_routines_digest


class _Store:
    def __init__(self, rows):
        self.rows = rows
        self.claimed = []

    def list_routines(self, **kw):
        return self.rows

    def list_runs(self, *a, **kw):
        return [{"status": "failed", "result_text": {"secret": "x"}}]

    def claim_missed_digest(self, occurrence):
        self.claimed.append(occurrence)
        return True

    def release_missed_digest(self, occurrence):
        pass


def test_daily_digest_garbage_rows_do_not_crash():
    rows = [
        {"next_run_at": "garbage", "name": "a", "routine_id": "1"},
        {"next_run_at": float("inf"), "name": "b", "routine_id": "2"},
        "junk",
        {"next_run_at": 99999999999999, "name": {"secret": 1},
         "routine_id": "3"},
    ]
    text = build_daily_digest_text(_Store(rows), "owner")
    assert "secret" not in text


def test_missed_digest_disabled_string_never_notifies():
    sent = []
    store = _Store([{"trigger_type": "schedule", "enabled": "false",
                     "next_run_at": 1, "routine_id": "r", "name": "n"}])
    out = send_missed_routines_digest(
        store, now=2000000000, notify=lambda t: sent.append(t) or True)
    assert out["status"] == "skipped"
    assert sent == [] and store.claimed == []


def test_missed_digest_garbage_rows_and_now_do_not_crash():
    store = _Store(["junk",
                    {"trigger_type": "schedule", "enabled": True,
                     "next_run_at": "garbage", "routine_id": "r"}])
    out = send_missed_routines_digest(store, now="garbage",
                                      notify=lambda t: True)
    assert out["status"] in ("skipped", "failed", "digested")


def test_package_digest_garbage_never_rides():
    assert _package_digest([{"path": "a"}]) == ""
    assert _package_digest(
        [{"path": {"secret": 1}, "sha256": "x", "size": "y"}]) == ""
    assert _package_digest("junk") == ""
    assert _package_digest(
        [{"path": "b", "sha256": "A" * 64, "size": True}]) == ""
    good = _package_digest([{"path": "b", "sha256": "a" * 64, "size": 3}])
    assert len(good) == 64
