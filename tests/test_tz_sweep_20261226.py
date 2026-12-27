"""tz-sweep: naive timestamps are UTC in this codebase (src/_time.py).

Reading a naive ISO stamp with ``.timestamp()`` interprets it as
*local* time, shifting the instant by the host offset; comparing an
aware ``now`` with a naive parsed stamp crashes.  These tests pin the
host to America/New_York so a UTC-default CI cannot mask the shift.
"""
from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone

import pytest

UTC = timezone.utc
NAIVE = "2026-01-01T00:00:00"
NAIVE_EPOCH = datetime(2026, 1, 1, tzinfo=UTC).timestamp()


@pytest.fixture(autouse=True)
def _ny_tz(monkeypatch):
    monkeypatch.setenv("TZ", "America/New_York")
    time.tzset()
    yield
    monkeypatch.delenv("TZ", raising=False)
    time.tzset()


def test_iso_epoch_or_none_naive_is_utc():
    from src.common.iso_time import iso_epoch_or_none

    assert iso_epoch_or_none(NAIVE) == NAIVE_EPOCH
    assert iso_epoch_or_none("2026-01-01T05:00:00+05:00") == NAIVE_EPOCH
    assert iso_epoch_or_none("not-a-time") is None
    assert iso_epoch_or_none("") is None
    assert iso_epoch_or_none(None) is None


def test_approval_epoch_naive_is_utc():
    from src.ai.approval import _epoch

    assert _epoch(NAIVE) == NAIVE_EPOCH


def test_inbox_legacy_hit_naive_utc_age():
    from src.gateway.inbox_store import _legacy_hit

    # Created 7d2h ago (naive UTC), TTL 7d: replay block has lapsed.
    # Reading it as New York local would make it 5h younger: still hit.
    created = (datetime.now(UTC) - timedelta(days=7, hours=2)).replace(
        tzinfo=None).isoformat()
    messages = [{"id": "m1", "created_at": created}]
    assert _legacy_hit(messages, ["m1"], time.time()) is False


def test_storage_soft_delete_uses_naive_utc():
    from src._time import utc_now
    from src.integrations.storage import OrmRepository

    class _Session:
        def commit(self):
            pass

    class _Entity:
        is_deleted = False
        deleted_at = None

    entity = _Entity()
    before = utc_now()
    OrmRepository(_Session(), _Entity).delete(entity)
    after = utc_now()
    assert entity.is_deleted is True
    assert before - timedelta(seconds=5) <= entity.deleted_at <= after


def test_feature_store_naive_expiry_does_not_crash():
    from src.mlops.feature_store import FeatureStore, FeatureValue

    store = FeatureStore.__new__(FeatureStore)
    future = (datetime.now(UTC) + timedelta(hours=1)).replace(
        tzinfo=None).isoformat()
    store._online_store = {"e:f": FeatureValue(
        feature_name="f", entity_key="e", value=1, expires_at=future)}
    store._cache_hits = 0
    store._cache_misses = 0
    got = store.get_feature("f", "e", compute_if_missing=False)
    assert got is not None and got.value == 1


def test_vault_rotation_aware_created_at():
    from src.integrations.vault.secret_manager import SecretManager

    class _Client:
        def read_secret(self, path):
            created = (datetime.now(UTC) - timedelta(days=1)).isoformat()
            return {"created_at": created}

    manager = SecretManager.__new__(SecretManager)
    manager._client = _Client()
    # 1 day old, limit 90: no rotation.  Aware stamp must not be
    # misread as unparseable (which fail-closed returns True).
    assert manager.check_rotation_needed("k", max_age_days=90) is False


def test_net_guard_naive_expiry_uses_dst_offset_of_that_date():
    from src.ai.net_guard import _entry_expired

    # 2026-07-01 00:00 in New York is EDT (-04:00) = 04:00Z, even
    # though "now" for the offset snapshot is in winter (EST).
    now = datetime(2026, 7, 1, 4, 30, tzinfo=UTC)
    assert _entry_expired({"expires_at": "2026-07-01T00:00:00"},
                          now=now) is True


def test_opportunity_interval_naive_is_utc():
    from src.ai.opportunity_radar import _interval_facts

    errors: dict = {}
    fact, local = _interval_facts(
        {"label": "x", "start": NAIVE, "end": "2026-01-01T01:00:00"},
        errors, "iv0_")
    assert fact["parse_valid"] is True
    assert local["_start_ts"] == NAIVE_EPOCH
    assert local["_end_ts"] == NAIVE_EPOCH + 3600


def test_digest_date_uses_digest_timezone():
    from datetime import date

    from src.tasks.routines import _digest_date

    # 2026-01-02T04:00Z is still 2026-01-01 20:00 in America/Tijuana,
    # the timezone the digest routines themselves run on.
    epoch = datetime(2026, 1, 2, 4, 0, tzinfo=UTC).timestamp()
    assert _digest_date(epoch) == date(2026, 1, 1)
