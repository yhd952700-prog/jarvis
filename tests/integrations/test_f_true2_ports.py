"""F-line code-level true-port batch 2 contract tests.

Rakazo organization_domains defaults ON since feature/rakazo-wire
(wired, advisory/fail-open; explicit opt-out); others default off.

Cases are carried over from the upstream test files read as plain text:
Rakazo organization-domains.test.ts, OpenMausBot admin-scope.test.ts
(only the admin-scope module's own cases; its limit-resets/PluginsPanel
cases belong to other modules), OpenClaw utf16-slice.test.ts (only the
utf16-slice cases; the grapheme cases belong to grapheme.ts).
"""

import asyncio

import pytest

from src.integrations.openclaw.utf16_slice import (
    OpenClawUtf16SliceDisabled,
    avoid_trailing_high_surrogate_break,
    slice_utf16_safe,
    truncate_utf16_safe,
    truncate_with_marker,
    utf16_slice_enabled,
)
from src.integrations.openmausbot.admin_scope import (
    OpenMausBotAdminScopeDisabled,
    admin_scope_enabled,
    lacks_admin_scope,
    reset_refused_routes,
    unless_refused,
)
from src.integrations.rakazo.organization_domains import (
    MAX_ORGANIZATION_ALLOWED_DOMAINS,
    RakazoOrganizationDomainsDisabled,
    email_matches_allowed_domains,
    normalize_allowed_domain,
    organization_domains_enabled,
)

RAKAZO_ENV = "JARVIS_RAKAZO_ORGANIZATION_DOMAINS_ENABLED"
OMB_ENV = "JARVIS_OPENMAUSBOT_ADMIN_SCOPE_ENABLED"
OC_ENV = "JARVIS_OPENCLAW_UTF16_SLICE_ENABLED"


@pytest.fixture()
def rakazo_on(monkeypatch):
    monkeypatch.setenv(RAKAZO_ENV, "1")


@pytest.fixture()
def omb_on(monkeypatch):
    monkeypatch.setenv(OMB_ENV, "1")
    reset_refused_routes()
    yield
    reset_refused_routes()


@pytest.fixture()
def oc_on(monkeypatch):
    monkeypatch.setenv(OC_ENV, "1")


# --- flag defaults (rakazo wired ON, others off) -----------------------


def test_rakazo_flag_defaults_on_others_off(monkeypatch):
    for env in (RAKAZO_ENV, OMB_ENV, OC_ENV):
        monkeypatch.delenv(env, raising=False)
    # Wired default-ON (feature/rakazo-wire); explicit opt-out below.
    assert organization_domains_enabled()
    assert normalize_allowed_domain("@Example.COM") == "example.com"
    monkeypatch.setenv(RAKAZO_ENV, "off")
    assert not organization_domains_enabled()
    with pytest.raises(RakazoOrganizationDomainsDisabled):
        normalize_allowed_domain("example.com")
    assert admin_scope_enabled()  # default ON 2026-12-19
    assert utf16_slice_enabled()  # default ON 2026-12-19
    monkeypatch.setenv(OMB_ENV, "0")
    assert not admin_scope_enabled()
    with pytest.raises(OpenMausBotAdminScopeDisabled):
        lacks_admin_scope({"status": 403, "message": "lacks the admin scope"})
    monkeypatch.setenv(OC_ENV, "0")
    assert not utf16_slice_enabled()
    with pytest.raises(OpenClawUtf16SliceDisabled):
        slice_utf16_safe("hello", 0)


# --- Rakazo organization-domains (upstream cases) ------------------------


@pytest.mark.usefixtures("rakazo_on")
def test_normalize_allowed_domain_lowercases_trims_drops_one_at():
    assert MAX_ORGANIZATION_ALLOWED_DOMAINS == 20
    assert normalize_allowed_domain("  @Example.COM ") == "example.com"
    assert normalize_allowed_domain("mail.example.co.uk") == "mail.example.co.uk"


@pytest.mark.usefixtures("rakazo_on")
@pytest.mark.parametrize(
    "raw",
    [
        "",
        "   ",
        "@@example.com",
        "user@example.com",
        "*.example.com",
        "https://example.com",
        "example.com/path",
        "exa mple.com",
        "localhost",
        "-example.com",
        "example-.com",
        ".example.com",
        "example.com.",
        "example..com",
        "messaging.invalid",
        "a" * 63 + "." + "b" * 63 + "." + "c" * 63 + "." + "d" * 9,
        "a" * 64 + ".com",
    ],
)
def test_normalize_allowed_domain_refuses(raw):
    assert normalize_allowed_domain(raw) is None


@pytest.mark.usefixtures("rakazo_on")
def test_email_matches_anyone_when_nothing_listed():
    assert email_matches_allowed_domains("anyone@anywhere.test", []) is True


@pytest.mark.usefixtures("rakazo_on")
def test_email_matches_only_whole_domain():
    allowed = ["example.com"]
    assert email_matches_allowed_domains(" Ada@EXAMPLE.com ", allowed) is True
    for email in [
        "ada@mail.example.com",
        "ada@notexample.com",
        "ada@example.com.evil.test",
        "ada@example.co",
        "ada@evil.test@example.com",
        "@example.com",
        "example.com",
    ]:
        assert email_matches_allowed_domains(email, allowed) is False, email


# --- OpenMausBot admin-scope (upstream cases) ----------------------------


class _Refusal(Exception):
    def __init__(self, message, status):
        super().__init__(message)
        self.message = message
        self.status = status


def _refusal():
    return _Refusal("forbidden: this session lacks the admin scope", 403)


@pytest.mark.usefixtures("omb_on")
def test_lacks_admin_scope_predicate():
    assert lacks_admin_scope(_refusal()) is True
    assert lacks_admin_scope(_Refusal("busy", 503)) is False
    assert lacks_admin_scope(_Refusal("forbidden", 403)) is False
    assert lacks_admin_scope({"status": 403, "message": "lacks the admin scope"})
    assert lacks_admin_scope(None) is False
    assert lacks_admin_scope("lacks the admin scope") is False


@pytest.mark.usefixtures("omb_on")
def test_unless_refused_latches_per_route():
    calls = []

    async def refused_request():
        calls.append(1)
        raise _refusal()

    async def ok_request():
        return {"call": None}

    async def offline_request():
        raise RuntimeError("offline")

    async def run():
        assert await unless_refused("/api/instances", refused_request, None) is None
        assert await unless_refused("/api/instances", refused_request, None) is None
        assert len(calls) == 1
        # Other routes are left alone.
        assert await unless_refused("/api/live/call", ok_request, None) == {"call": None}
        with pytest.raises(RuntimeError, match="offline"):
            await unless_refused("/api/live/call", offline_request, None)

    asyncio.run(run())


@pytest.mark.usefixtures("omb_on")
def test_unless_refused_keeps_asking_after_other_failure():
    calls = []

    async def busy_request():
        calls.append(1)
        raise _Refusal("busy", 503)

    async def run():
        for _ in range(2):
            with pytest.raises(_Refusal):
                await unless_refused("/api/limits", busy_request, None)
        assert len(calls) == 2

    asyncio.run(run())


# --- OpenClaw utf16-slice (upstream cases) -------------------------------


@pytest.mark.usefixtures("oc_on")
@pytest.mark.parametrize(
    "text,start,end,expected",
    [
        ("hello", 0, 3, 3),
        ("hello", 0, 5, 5),
        ("a\U0001f916b", 0, 2, 1),
        ("\U0001f916b", 0, 1, 2),
        ("a\U0001f916b", 1, 2, 3),
    ],
)
def test_avoid_trailing_high_surrogate_break(text, start, end, expected):
    assert avoid_trailing_high_surrogate_break(text, start, end) == expected


@pytest.mark.usefixtures("oc_on")
@pytest.mark.parametrize(
    "args,expected",
    [
        (("hello world", -5), "world"),
        (("hello world", 0, -6), "hello"),
        (("hello", 10), ""),
        (("hello", 0, 10), "hello"),
        (("hello", 3, 1), ""),
        (("\U0001f468‍\U0001f469‍\U0001f467‍\U0001f466", 0),
         "\U0001f468‍\U0001f469‍\U0001f467‍\U0001f466"),
        (("\U0001f468\U0001f469", 1, 3), ""),
        (("\U0001f468\U0001f469", 0, 1), ""),
        (("hello", 2), "llo"),
    ],
)
def test_slice_utf16_safe(args, expected):
    assert slice_utf16_safe(*args) == expected


@pytest.mark.usefixtures("oc_on")
@pytest.mark.parametrize(
    "args,expected",
    [
        (("hello", 10), "hello"),
        (("hello", 0), ""),
        (("hello", -1), ""),
        (("hello world", 5.7), "hello"),
        (("\U0001f468\U0001f469", 1), ""),
    ],
)
def test_truncate_utf16_safe(args, expected):
    assert truncate_utf16_safe(*args) == expected


@pytest.mark.usefixtures("oc_on")
@pytest.mark.parametrize(
    "text,max_len,marker,reserve,trim_end,expected",
    [
        ("hello", 5, "...", 3, False, "hello"),
        ("hello world", 8, "...", 3, False, "hello..."),
        ("hello world", 5, "...", 0, False, "hello..."),
        ("hello   world", 9, "...", 3, True, "hello..."),
        ("ab\U0001f680tail", 4, "…", 1, False, "ab…"),
        ("hello", 0, "…", 1, False, "…"),
    ],
)
def test_truncate_with_marker(text, max_len, marker, reserve, trim_end, expected):
    assert (
        truncate_with_marker(
            text, max_len, marker=marker, reserve=reserve, trim_end=trim_end
        )
        == expected
    )
