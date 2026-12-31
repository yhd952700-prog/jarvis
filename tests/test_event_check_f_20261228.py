"""event-check-f guards: residual evil/identity/metadata shapes."""
from datetime import datetime, timezone
from enum import Enum

from src.common.event_value import (
    attribution_id, bounded_event_payload, counter_or_zero,
    history_limit, max_dead_letters_or_default,
    max_history_or_default, metadata_or_empty, scope_or_closed,
    summary_text_or_empty, timestamp_or_none,
)


class EvilInt(int):
    def __lt__(self, other):
        raise RuntimeError("boom")

    def __gt__(self, other):
        raise RuntimeError("boom")


def test_evil_int_subclass_never_crashes():
    assert history_limit(EvilInt(5)) == 0
    assert max_history_or_default(EvilInt(5)) == 10000
    assert counter_or_zero(EvilInt(5)) == 0
    assert max_dead_letters_or_default(EvilInt(5)) == 1000
    assert history_limit(5) == 5


def test_evil_datetime_and_enum_and_future():
    class EvilDT(datetime):
        def astimezone(self, *args):
            raise RuntimeError("boom")

    assert timestamp_or_none(
        EvilDT(2026, 1, 1, tzinfo=timezone.utc)) is None
    assert timestamp_or_none(datetime(9999, 12, 31)) is None
    assert timestamp_or_none(datetime(2026, 1, 1)) == datetime(2026, 1, 1)

    class EvilEnum(Enum):
        A = "L1"

        @property
        def value(self):
            raise RuntimeError("boom")

    assert scope_or_closed(EvilEnum.A) == "L7"


def test_attribution_second_identity_refused():
    for raw in ("agent:alice", "human/alice", "CON", "con.txt",
                "alice.", "alice:ads", "alice%3aads", "a/b",
                "../alice"):
        assert attribution_id(raw) is None, raw
    assert attribution_id("alice") == "alice"
    assert attribution_id("human:alice") == "alice"
    assert attribution_id("café") == "café"
    assert attribution_id("task-123") == "task-123"


def test_metadata_synonyms_case_dup_nested_secret():
    out = metadata_or_empty({
        "pwd": "x", "cvv": "1", "signature": "s",
        "signing_key": "k", "api.key": "k2", "a_p_i_key": "k3",
        "Name": "a", "name": "b",
        "nested": {"api_key": "v", "ok": 1},
        "lst": [{"token": "v"}, 2],
        "keep": "yes",
    })
    assert out == {"nested": {"ok": 1}, "lst": [{}, 2],
                   "keep": "yes"}


def test_payload_shadow_keys_and_negative_zero():
    out = bounded_event_payload({
        "api_key": "v", "pwd": "x", "a\nb": "v",
        "x": -0.0, "ok": "hello",
    })
    assert out == {"x": 0.0, "ok": "hello"}
    assert str(out["x"]) == "0.0"
    assert "s.k-" not in summary_text_or_empty(
        "s.k-abcdefgh12345678 end")
