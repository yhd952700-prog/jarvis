"""dateutil 唯一 ISO8601 时间解析权威等价/负测（全球扩展第十二批分片 A）。

旧面：src 内 24 处手写 ``replace("Z", "+00:00")`` + ``datetime.fromisoformat``
（19 个文件）。实测旧面拒绝合法 ISO8601 的小写 ``z`` 后缀与序数日
（``2026-353``），且全串替换不是后缀限定。

新契约（src/common/iso_time.parse_iso_datetime 单出口，
python-dateutil ``parser.isoparse``，已直接声明 >=2.9.0,<3.0.0、
锁 2.9.0.post0、此前 src 零 import）：
- 旧面已正确的输入（Z/偏移/naive/日期/基本格式/周历/小数秒）逐值不变，
  naive 仍 naive（无时区语义归调用方既有逻辑，不擅自盖 UTC）；
- 小写 z、序数日按 ISO8601 正确解析（旧面误拒）；
- 非法输入 fail-closed 抛 ValueError，绝不猜测修补（不接受
  ``2026/12/19``、``Dec 19 2026`` 等非 ISO 串）；
- 调用方错误契约不变：None 回落、过期 fail-closed、中文报错各保留。
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from src.common.iso_time import parse_iso_datetime

UTC = timezone.utc


# ---------------------------------------------------------------------------
# 等价面：旧面已正确的输入逐值不变
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("2026-12-19T12:00:00Z", datetime(2026, 12, 19, 12, tzinfo=UTC)),
        ("2026-12-19T12:00:00+00:00", datetime(2026, 12, 19, 12, tzinfo=UTC)),
        (
            "2026-12-19T12:00:00.123+08:00",
            datetime(2026, 12, 19, 12, 0, 0, 123000,
                     tzinfo=timezone(timedelta(hours=8))),
        ),
        ("2026-12-19 12:00:00+00:00", datetime(2026, 12, 19, 12, tzinfo=UTC)),
        ("2026-12-19T12:00:00", datetime(2026, 12, 19, 12)),  # naive 仍 naive
        ("2026-12-19", datetime(2026, 12, 19)),  # 日期 -> 午夜 naive
        ("20261219T120000Z", datetime(2026, 12, 19, 12, tzinfo=UTC)),
        ("2026-W51-6T12:00:00Z", datetime(2026, 12, 19, 12, tzinfo=UTC)),
        (
            "2026-12-19T12:00:00.123456789Z",
            datetime(2026, 12, 19, 12, 0, 0, 123456, tzinfo=UTC),
        ),
        ("2026-12-19T12:00:00,5Z",
         datetime(2026, 12, 19, 12, 0, 0, 500000, tzinfo=UTC)),
        ("2026-12-19T12:00:00+0000", datetime(2026, 12, 19, 12, tzinfo=UTC)),
        ("2026-12-19T12:00:00+00", datetime(2026, 12, 19, 12, tzinfo=UTC)),
        ("2026-12-19T12:00Z", datetime(2026, 12, 19, 12, tzinfo=UTC)),
        ("2026-12-19T12Z", datetime(2026, 12, 19, 12, tzinfo=UTC)),
        (" 2026-12-19T12:00:00Z ", datetime(2026, 12, 19, 12, tzinfo=UTC)),
        ("0001-01-01T00:00:00Z", datetime(1, 1, 1, tzinfo=UTC)),
        ("9999-12-31T23:59:59Z",
         datetime(9999, 12, 31, 23, 59, 59, tzinfo=UTC)),
    ],
)
def test_equivalent_inputs_unchanged(raw, expected):
    assert parse_iso_datetime(raw) == expected


def test_naive_stays_naive():
    assert parse_iso_datetime("2026-12-19T12:00:00").tzinfo is None


# ---------------------------------------------------------------------------
# 新语义：旧面误拒的合法 ISO8601
# ---------------------------------------------------------------------------


def test_lowercase_z_accepted():
    assert parse_iso_datetime("2026-12-19T12:00:00z") == datetime(
        2026, 12, 19, 12, tzinfo=UTC
    )


def test_ordinal_date_accepted():
    assert parse_iso_datetime("2026-353T12:00:00Z") == datetime(
        2026, 12, 19, 12, tzinfo=UTC
    )


# ---------------------------------------------------------------------------
# 负测：非法输入 fail-closed
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "   ",
        "not-a-date",
        "2026-13-01T12:00:00Z",
        "2026-02-30T12:00:00Z",
        "2026-12-19T25:00:00Z",
        "2026-12-19T12:00:60Z",
        "2026/12/19 12:00:00",
        "Dec 19 2026",
        "2026-12-19T12:00:00Zjunk",
        "2026-12-19TZ",
        "2026-12-19T12:00:00+25:00",
    ],
)
def test_invalid_inputs_raise_value_error(raw):
    with pytest.raises(ValueError):
        parse_iso_datetime(raw)


def test_non_string_raises_type_error():
    with pytest.raises(TypeError):
        parse_iso_datetime(None)  # type: ignore[arg-type]


# ---------------------------------------------------------------------------
# 调用方契约不变
# ---------------------------------------------------------------------------


def test_global_legacy_parse_iso_contract():
    from src.common.global_legacy import parse_iso

    assert parse_iso("2026-12-19T12:00:00Z") == datetime(
        2026, 12, 19, 12, tzinfo=UTC
    )
    # 无时区按 UTC（既有口径）
    assert parse_iso("2026-12-19T12:00:00") == datetime(
        2026, 12, 19, 12, tzinfo=UTC
    )
    assert parse_iso("2026-12-19T12:00:00z") == datetime(
        2026, 12, 19, 12, tzinfo=UTC
    )
    assert parse_iso("garbage") is None
    assert parse_iso("") is None
    assert parse_iso(None) is None


def test_gateway_none_fallback_contracts():
    from src.gateway.account_memory import _parse_time as memory_parse
    from src.gateway.recovery_handoff import _parse_time as handoff_parse
    from src.gateway.skill_runtime import _parse_iso as skill_parse
    from src.gateway.status import _parse_iso8601
    from src.observability.death_report import _parse_iso as death_parse

    for parse in (skill_parse, _parse_iso8601, death_parse):
        assert parse("2026-12-19T12:00:00Z") == datetime(
            2026, 12, 19, 12, tzinfo=UTC
        )
        assert parse("2026-12-19T12:00:00z") == datetime(
            2026, 12, 19, 12, tzinfo=UTC
        )
        assert parse("garbage") is None
        assert parse("") is None
    for parse in (memory_parse, handoff_parse):
        # 无时区按 UTC（既有口径）
        assert parse("2026-12-19T12:00:00") == datetime(
            2026, 12, 19, 12, tzinfo=UTC
        )
        assert parse("garbage") is None


def test_expiry_fail_closed_contracts():
    from src.gateway.export_authorization import _is_active
    from src.kernels.identity._accounts import is_expired

    future = (datetime.now(UTC) + timedelta(days=1)).isoformat()
    past = (datetime.now(UTC) - timedelta(days=1)).isoformat()
    assert _is_active({"expires_at": future}) is True
    assert _is_active({"expires_at": past}) is False
    # 解析不出的过期时间 fail-closed：不放行
    assert _is_active({"expires_at": "garbage"}) is False
    assert is_expired(future) is False
    assert is_expired(past) is True
    assert is_expired("garbage") is True
    assert is_expired(None) is True


def test_knowledge_expiry_normalize_contract():
    from src.ai.knowledge.service import _normalize_expiry

    assert _normalize_expiry("2026-12-19") == "2026-12-19T23:59:59"
    assert _normalize_expiry("2026-12-19T12:00:00Z") is not None
    assert _normalize_expiry("2026-12-19T12:00:00z") is not None
    assert _normalize_expiry("") is None
    with pytest.raises(Exception):
        _normalize_expiry("garbage")


def test_net_guard_expiry_contract():
    from src.ai.net_guard import _entry_expired, validate_allowlist_entry

    entry, error = validate_allowlist_entry(
        {"host": "example.com", "label": "test", "reason": "test",
         "expires_at": "2999-01-01T00:00:00z"}
    )
    assert error is None and entry is not None
    entry, error = validate_allowlist_entry(
        {"host": "example.com", "label": "test", "reason": "test",
         "expires_at": "garbage"}
    )
    assert entry is None and error is not None
    assert _entry_expired({"expires_at": "2000-01-01T00:00:00Z"}) is True
    assert _entry_expired({"expires_at": "2999-01-01T00:00:00Z"}) is False
    # 解析不出按已过期 fail-closed
    assert _entry_expired({"expires_at": "garbage"}) is True


def test_web_research_iso_contract():
    from src.ai.web_research import _iso

    assert _iso("2026-12-19T12:00:00Z") != ""
    assert _iso("2026-12-19T12:00:00z") != ""
    assert _iso("garbage") == ""
    assert _iso("") == ""
