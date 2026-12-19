"""F-line code-level true-port contract tests.

Rakazo email_typo defaults ON since feature/rakazo-wire (wired,
advisory/fail-open; explicit opt-out); other ports default off.

Rakazo and OpenClaw cases are carried over from the upstream test
files read as plain text (email-typo.test.ts, balanced-json.test.ts);
OpenMausBot adaptive-poll has no upstream test file beside it, so its
cases assert the source semantics directly with a fake timer.
"""

import pytest

from src.integrations.openclaw.balanced_json import (
    BalancedJsonFragment,
    OpenClawBalancedJsonDisabled,
    balanced_json_enabled,
    extract_balanced_json_fragments,
    extract_balanced_json_prefix,
)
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
OC_ENV = "JARVIS_OPENCLAW_BALANCED_JSON_ENABLED"


@pytest.fixture()
def rakazo_on(monkeypatch):
    monkeypatch.setenv(RAKAZO_ENV, "1")


@pytest.fixture()
def omb_on(monkeypatch):
    monkeypatch.setenv(OMB_ENV, "1")


@pytest.fixture()
def oc_on(monkeypatch):
    monkeypatch.setenv(OC_ENV, "1")


def test_wired_flags_default_on_others_off(monkeypatch):
    # Rakazo email_typo + OpenMausBot adaptive_poll 已接真实路径：默认开。
    for env in (RAKAZO_ENV, OMB_ENV, OC_ENV):
        monkeypatch.delenv(env, raising=False)
    # Wired default-ON (feature/rakazo-wire); explicit opt-out below.
    assert email_typo_enabled() is True
    assert suggest_email_correction("sam@gmial.com") == "sam@gmail.com"
    monkeypatch.setenv(RAKAZO_ENV, "0")
    assert email_typo_enabled() is False
    assert adaptive_poll_enabled() is True
    assert balanced_json_enabled() is True  # default ON 2026-12-19
    with pytest.raises(RakazoEmailTypoDisabled):
        suggest_email_correction("sam@gmial.com")
    monkeypatch.setenv(OMB_ENV, "0")
    assert adaptive_poll_enabled() is False
    with pytest.raises(OpenMausBotAdaptivePollDisabled):
        create_adaptive_scheduler(lambda: 1, lambda: None)
    monkeypatch.setenv(OC_ENV, "0")
    assert balanced_json_enabled() is False
    with pytest.raises(OpenClawBalancedJsonDisabled):
        extract_balanced_json_prefix('{"a":1}')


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


@pytest.mark.parametrize(
    ("raw", "json"),
    [
        ('prefix "notjson{here}" middle {"a":[1,{"b":"c"}]} suffix', '{"a":[1,{"b":"c"}]}'),
        ('prefix "array[here]" then [1,{"b":"c"}]', '[1,{"b":"c"}]'),
        ('banner "use { to begin JSON" actual {"ok":true}', '{"ok":true}'),
        ('banner "example {\\"error\\":true}" actual {"ok":true}', '{"ok":true}'),
    ],
)
def test_oc_skips_quoted_prose_when_requested(oc_on, raw, json):
    start = raw.index(json)
    assert extract_balanced_json_prefix(raw, skip_quoted_openers=True) == (
        BalancedJsonFragment(json=json, start_index=start, end_index=start + len(json) - 1)
    )


@pytest.mark.parametrize(
    "raw",
    [
        'banner "unterminated prose {"ok":true}',
        '"first {not}" then "unterminated no JSON',
        'banner "{example}"',
    ],
)
def test_oc_no_recovery_across_ambiguous_quotes(oc_on, raw):
    assert extract_balanced_json_prefix(raw, skip_quoted_openers=True) is None


def test_oc_object_only_fragments_across_quoted_spans(oc_on):
    raw = '"{fake}" [0] {"first":1} "use { here" {"second":2}'
    fragments = extract_balanced_json_fragments(
        raw, openers=["{"], skip_quoted_openers=True
    )
    assert [f.json for f in fragments] == ['{"first":1}', '{"second":2}']
    for fragment in fragments:
        assert fragment.start_index == raw.index(fragment.json)
        assert fragment.end_index == fragment.start_index + len(fragment.json) - 1


@pytest.mark.parametrize(
    ("raw", "json"),
    [
        ('prefix "notjson[1]" middle {"a":1}', "[1]"),
        ('prefix {"token": } suffix', '{"token": }'),
        ('banner "unterminated prose {"ok":true}', '{"ok":true}'),
    ],
)
def test_oc_delimiter_first_by_default(oc_on, raw, json):
    start = raw.index(json)
    expected = BalancedJsonFragment(
        json=json, start_index=start, end_index=start + len(json) - 1
    )
    assert extract_balanced_json_prefix(raw) == expected
    assert extract_balanced_json_prefix(raw, skip_quoted_openers=False) == expected


def test_oc_no_fragment_and_bad_openers(oc_on):
    assert extract_balanced_json_prefix("no json here") is None
    assert extract_balanced_json_fragments("no json here") == []
    with pytest.raises(ValueError):
        extract_balanced_json_prefix("{}", openers=["("])
