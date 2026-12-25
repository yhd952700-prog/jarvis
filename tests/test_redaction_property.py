"""Hypothesis property tests (whitehat suitable dev/CI, 2026-12-25).
MPL-2.0 dev/test only; not shipped.

2026-12-25 (whitehat-dev): expanded after the recorded finding that an
exotic brace local-part email ({@A.AC shape) was not redacted. The local
part now follows RFC 5322 dot-atom / atext, so the property below
generates the full atext alphabet, not only [a-z0-9._%+-].
"""
import pytest

hypothesis = pytest.importorskip("hypothesis")
from hypothesis import given, settings, strategies as st  # noqa: E402

from src.common.redaction import leak_violations, redact_text  # noqa: E402


@given(st.text(max_size=200))
@settings(max_examples=100, deadline=None)
def test_redact_idempotent(text):
    once = redact_text(text)
    assert redact_text(once) == once


_EMAIL = st.from_regex(
    r"[a-z0-9._%+-]{1,20}@[a-z0-9.-]{1,20}\.[a-z]{2,6}", fullmatch=True
)


@given(_EMAIL)
@settings(max_examples=50, deadline=None)
def test_realistic_email_removed(addr):
    assert addr not in redact_text(f"contact {addr} end")


# RFC 5322 atext: the full set legal in an unquoted local part.
_ATEXT = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789!#$%&'*+-/=?^_`{|}~"
_SEGMENT = st.text(alphabet=_ATEXT, min_size=1, max_size=12)
_LOCAL = st.lists(_SEGMENT, min_size=1, max_size=3).map(".".join)
_DOMAIN = st.from_regex(r"[a-z0-9-]{1,12}\.[a-z]{2,6}", fullmatch=True)
_EXOTIC_EMAIL = st.tuples(_LOCAL, _DOMAIN).map(lambda p: f"{p[0]}@{p[1]}")


@given(_EXOTIC_EMAIL)
@settings(max_examples=100, deadline=None)
def test_atext_local_part_email_removed(addr):
    out = redact_text(f"contact {addr} end")
    assert addr not in out
    # The domain must not survive either (partial redaction is a leak).
    assert addr.split("@", 1)[1] not in out
    # Independent leak check must see the raw address and clear the output.
    assert "邮箱地址" in leak_violations(addr)
    assert leak_violations(out) == []


@pytest.mark.parametrize(
    "addr",
    [
        "{@A.AC",
        "{user}@example.com",
        "a|b@example.com",
        "~user@example.com",
        "user!tag@example.com",
        "o'hara@example.com",
        "user+tag@example.co.uk",
        # Dot-anomaly local parts (CI shard9, 2026-12-25): leading /
        # trailing / consecutive / all dots must not leak whole or in part.
        ".@0.aa",
        "a.@b.aa",
        "a..b@c.aa",
        "..@a.aa",
        ".a@b.aa",
        "\u5f20\u4e09@example.com",  # unicode (EAI) local part
    ],
)
def test_exotic_local_part_shapes_removed(addr):
    out = redact_text(f"mail {addr} ok")
    assert addr not in out
    assert "邮箱地址" in leak_violations(addr)


@pytest.mark.parametrize(
    "text",
    [
        "meet @ noon. Tomorrow works",
        "@pytest.mark.parametrize is a decorator",
        "version 1.2 @ build 3.4 shipped",
        "price is $5 @ the store",
        "a != b and c == d",
        "see section 3 @ page 12.5 for details",
    ],
)
def test_normal_text_with_at_sign_survives(text):
    assert redact_text(text) == text
    assert leak_violations(text) == []
