"""ci-check-cluster-a26: extreme aware stamps (9999-12-31 with
a negative offset, 0001-01-01 with a positive one) overflowed
astimezone(UTC) and crashed judgement faces instead of reading
garbage/None/now; epoch arithmetic faces now compute exactly."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from src.common.asn1_der import DerError, encode_generalized_time
from src.common.cost_value import _cost_cli_stamp_or_none
from src.common.event_value import timestamp_or_none
from src.common.expiry import _micros
from src.common.expiry_value import expiry_moment_or_none
from src.common.limit_value import judged_quota_expiry
from src.common.memory_value import judged_recall_moment
from src.common.model_value import model_datetime_or_none
from src.common.money_time import format_in_zone
from src.common.perception_value import timestamp_or_now
from src.common.policy_value import epoch_us
from src.common.reminder_value import _judged_run_at, \
    judged_reminder_spec
from src.common.restore_value import _parse_stamp as restore_stamp
from src.common.trash_value import _parse_stamp as trash_stamp, \
    judged_moment

MAX_DT = datetime.max.replace(
    tzinfo=timezone(timedelta(hours=-23, minutes=-59)))
MIN_DT = datetime.min.replace(
    tzinfo=timezone(timedelta(hours=23, minutes=59)))
MAX_ISO = "9999-12-31T23:59:59-23:59"
MIN_ISO = "0001-01-01T00:00:00+23:59"
NOW = datetime.now(timezone.utc)


def test_extreme_datetime_faces_refuse_not_crash():
    assert expiry_moment_or_none(MAX_DT) is None
    assert expiry_moment_or_none(MIN_DT) is None
    assert judged_recall_moment(MAX_DT) is None
    assert judged_recall_moment(MIN_DT) is None
    assert judged_moment(MAX_DT) is None
    assert judged_moment(MIN_DT) is None
    assert timestamp_or_none(MIN_DT) is None
    assert judged_quota_expiry(MAX_DT, NOW) is False
    assert judged_quota_expiry(NOW, MIN_DT) is False
    stamp = timestamp_or_now(MAX_DT)
    # Fresh now, not module NOW: shard collection can lag
    # minutes behind import, and the stamp is real now
    # (orphan cluster48, CI diff was 353s of queue time).
    assert abs((stamp - datetime.now(timezone.utc))
               .total_seconds()) < 60
    spec = SimpleNamespace(
        title="x", repeat_kind="daily", run_at=MAX_DT,
        weekday=None, hour=9, minute=0, lead_minutes=5)
    assert judged_reminder_spec(spec) is None
    with pytest.raises(DerError):
        encode_generalized_time(MAX_DT)
    with pytest.raises(DerError):
        encode_generalized_time(MIN_DT)
    with pytest.raises(ValueError):
        format_in_zone(
            datetime.max.replace(tzinfo=timezone.utc),
            "Asia/Shanghai")


def test_extreme_iso_faces_refuse_not_crash():
    assert _cost_cli_stamp_or_none(MAX_ISO) is None
    assert _cost_cli_stamp_or_none(MIN_ISO) is None
    assert model_datetime_or_none(MAX_ISO) is None
    assert _judged_run_at(MAX_ISO) == ""
    assert _judged_run_at(MIN_ISO) == ""
    assert restore_stamp(MAX_ISO) is None
    assert restore_stamp(MIN_ISO) is None
    assert trash_stamp(MAX_ISO) is None
    assert trash_stamp(MIN_ISO) is None


def test_epoch_arithmetic_exact_and_benign_unchanged():
    assert epoch_us(datetime(1970, 1, 1, tzinfo=timezone.utc)) == 0
    aware = datetime(2026, 6, 1, 12, 0, tzinfo=timezone(
        timedelta(hours=8)))
    assert epoch_us(aware) == epoch_us(
        datetime(2026, 6, 1, 4, 0, tzinfo=timezone.utc))
    # Extreme aware stamps yield their exact value, no crash.
    assert epoch_us(MAX_DT) > epoch_us(
        datetime(9999, 1, 1, tzinfo=timezone.utc))
    assert epoch_us(MIN_DT) < epoch_us(
        datetime(1, 1, 2, tzinfo=timezone.utc))
    assert _micros(aware) == str(epoch_us(aware))
    assert int(_micros(MAX_DT)) == epoch_us(MAX_DT)
    # Benign stamps still convert.
    assert expiry_moment_or_none(aware) == datetime(2026, 6, 1, 4, 0)
    assert judged_moment(aware) == datetime(
        2026, 6, 1, 4, 0, tzinfo=timezone.utc)
    assert _judged_run_at("2027-01-01T09:00:00+08:00") == \
        "2027-01-01T01:00:00"
