"""F-line code-level true-port contract tests.

Rakazo email_typo defaults ON since feature/rakazo-wire (wired,
advisory/fail-open; explicit opt-out); other ports default off.

Rakazo cases are carried over from the upstream test file read as
plain text (email-typo.test.ts);
OpenMausBot adaptive-poll has no upstream test file beside it, so its
cases assert the source semantics directly with a fake timer.
"""

import pytest

from src.integrations.openmausbot.adaptive_poll import (
    OpenMausBotAdaptivePollDisabled,
    adaptive_poll_enabled,
    create_adaptive_scheduler,
)
from src.integrations.rakazo.email_typo import (
    RakazoEmailTypoDisabled,
    email_typo_enabled,
    suggest_email_correction,
)

RAKAZO_ENV = "JARVIS_RAKAZO_EMAIL_TYPO_ENABLED"
OMB_ENV = "JARVIS_OPENMAUSBOT_ADAPTIVE_POLL_ENABLED"


@pytest.fixture()
def rakazo_on(monkeypatch):
    monkeypatch.setenv(RAKAZO_ENV, "1")


@pytest.fixture()
def omb_on(monkeypatch):
    monkeypatch.setenv(OMB_ENV, "1")


def test_wired_flags_default_on_others_off(monkeypatch):
    # Rakazo email_typo + OpenMausBot adaptive_poll 已接真实路径：默认开。
    for env in (RAKAZO_ENV, OMB_ENV):
        monkeypatch.delenv(env, raising=False)
    # Wired default-ON (feature/rakazo-wire); explicit opt-out below.
    assert email_typo_enabled() is True
    assert suggest_email_correction("sam@gmial.com") == "sam@gmail.com"
    monkeypatch.setenv(RAKAZO_ENV, "0")
    assert email_typo_enabled() is False
    assert adaptive_poll_enabled() is True
    with pytest.raises(RakazoEmailTypoDisabled):
        suggest_email_correction("sam@gmial.com")
    monkeypatch.setenv(OMB_ENV, "0")
    assert adaptive_poll_enabled() is False
    with pytest.raises(OpenMausBotAdaptivePollDisabled):
        create_adaptive_scheduler(lambda: 1, lambda: None)


@pytest.mark.parametrize(
    ("email", "expected"),
    [
        ("sam@gmail.con", "sam@gmail.com"),
        ("sam@gamil.com", "sam@gmail.com"),
        ("sam@gmial.com", "sam@gmail.com"),
        ("sam@gmailc.om", "sam@gmail.com"),
        ("sam@gmail.come", "sam@gmail.com"),
        ("sam@gmai.com", "sam@gmail.com"),
        ("sam@gmail.vom", "sam@gmail.com"),
        ("sam@outloook.com", "sam@outlook.com"),
        ("sam@hotmial.com", "sam@hotmail.com"),
        ("sam@qq.con", "sam@qq.com"),
        ("Sam@GMAIL.CON ", "Sam@gmail.com"),
        ("sam@example.con", "sam@example.com"),
        ("sam@gmial.con", "sam@gmail.com"),
        ("sam@gmail.om", "sam@gmail.com"),
        ("sam@gmailcom", "sam@gmail.com"),
    ],
)
def test_rakazo_suggests_fix(rakazo_on, email, expected):
    assert suggest_email_correction(email) == expected


@pytest.mark.parametrize(
    "email",
    [
        "sam@gmail.com",
        "sam@126.com",
        "sam@gmx.com",
        "sam@gmx.de",
        "sam@ymail.com",
        "sam@hey.com",
        "sam@web.de",
        "sam@hotmail.co.uk",
        "sam@outlook.de",
        "sam@company.co",
        "sam@company.io",
        "sam@protonmail.ch",
        "sam@hotmail.ca",
        "sam@yahoo.ca",
        "sam@gm.com",
        "sam@ge.com",
        "sam@aon.com",
        "sam@cloud.com",
        "sam@qq.co",
        "sam@" + "x" * 100_000 + ".com",
        "sam",
        "@gmail.con",
    ],
)
def test_rakazo_leaves_alone(rakazo_on, email):
    assert suggest_email_correction(email) is None


class _FakeTimer:
    def __init__(self, delay_ms, callback):
        self.delay_ms = delay_ms
        self.callback = callback
        self.cancelled = False

    def cancel(self):
        self.cancelled = True

    def fire(self):
        self.callback()


def _scheduler(omb_on, delays, runs):
    timers = []

    def factory(delay_ms, callback):
        timer = _FakeTimer(delay_ms, callback)
        timers.append(timer)
        return timer

    scheduler = create_adaptive_scheduler(
        lambda: delays.pop(0), lambda: runs.append(1), timer_factory=factory
    )
    return scheduler, timers


def test_omb_delay_computed_at_schedule_and_clamped(omb_on):
    runs = []
    scheduler, timers = _scheduler(omb_on, [5000, -50], runs)
    scheduler.schedule()
    assert timers[-1].delay_ms == 5000
    scheduler.schedule()
    assert timers[0].cancelled is True  # reschedule clears previous
    assert timers[-1].delay_ms == 0  # clamped at >= 0
    timers[-1].fire()
    assert runs == [1]
    assert scheduler.pending is False


def test_omb_cancel_is_terminal_and_idempotent(omb_on):
    runs = []
    scheduler, timers = _scheduler(omb_on, [100], runs)
    scheduler.schedule()
    scheduler.cancel()
    scheduler.cancel()
    assert timers[-1].cancelled is True
    timers[-1].fire()  # stale fire after cancel must not run
    assert runs == []
    scheduler.schedule()  # no-op after cancel, no new timer
    assert len(timers) == 1
    assert scheduler.cancelled is True
