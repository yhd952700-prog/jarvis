"""ci-orphan-cluster51 guard: three ci93 faces.

1. Currency numeric-string amount ("100") converts; garbage,
   negative, bool and underscore spellings refuse.
2. Provider content block drops leet secret keys (p@ssword)
   instead of sinking the whole message.
3. Scheduler garbage env raises ValueError, not TypeError from
   set|tuple union with the policy OFF_WORDS tuple.
"""
from datetime import date

import pytest


def test_currency_string_amount(monkeypatch):
    import src.common.currency_convert as cc

    class _Fake:
        def convert(self, value, src, dst, date=None):
            return value * 7.0

    monkeypatch.setattr(cc, "_converter", _Fake())
    assert cc.convert_currency("100", "usd", "cny",
                               on=date(2026, 11, 20)) == 700.0
    assert cc.convert_currency(100, "USD", "EUR",
                               on="2026-11-20") == 700.0
    for bad in ("x", "-5", "1_000", "", "inf", "nan", True, None,
                10 ** 400):
        assert cc.convert_currency(bad, "USD", "EUR",
                                   on=date(2026, 11, 20)) is None


def test_provider_block_drops_leet_secret_key():
    from src.common import provider_value as p

    msgs = p.judged_chat_messages(
        [{"role": "user", "content": [
            {"type": "text", "magic_link": "x", "p@ssword": "y",
             "text": "hi"}]}],
        ["user"], allow_block_content=True)
    assert msgs == [{"role": "user", "content": [
        {"type": "text", "text": "hi"}]}]


def test_scheduler_garbage_env_value_error(monkeypatch):
    from src.tasks.scheduler_host import (
        SCHEDULER_HOST_ENV, hosting_enabled)

    monkeypatch.setenv(SCHEDULER_HOST_ENV, "maybe")
    with pytest.raises(ValueError):
        hosting_enabled()
    monkeypatch.setenv(SCHEDULER_HOST_ENV, "1")
    assert hosting_enabled() is True
    monkeypatch.setenv(SCHEDULER_HOST_ENV, "0")
    assert hosting_enabled() is False
