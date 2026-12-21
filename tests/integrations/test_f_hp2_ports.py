"""Tests for F-line Hermes + Paperclip batch-2 ports.

Cases ported from upstream test semantics:
  * Hermes tests/utils/test_ansi_strip.py @ f475d8c (strip_ansi /
    sanitize_display_text). Upstream has no dedicated cases there for
    strip_unicode_tags / bidi / deep variants; those below follow the
    upstream utils/text.py documented behaviour.
  * Paperclip packages/shared/src/account-handle.test.ts @ 76e93e6.
    Its final case imports the validators/secret.ts schema (another
    module, not ported); here it is carried as the equivalent semantic
    constraint: every accepted handle matches the secret-key character
    class and fits the 120-char secret-key limit.

Both ports are feature-flagged OFF by default; tests enable explicitly.
"""
import re

import pytest

from src.integrations.hermes import (
    HermesTextSanitizeDisabled,
    sanitize_display_text,
    strip_ansi,
    strip_tool_metadata_text,
    strip_unicode_tags,
    strip_unicode_tags_deep,
)
from src.integrations.paperclip import (
    ACCOUNT_HANDLE_MAX_LENGTH,
    PaperclipAccountHandleDisabled,
    to_account_handle,
)

E = {"enabled": True}


# -- feature flags ----------------------------------------------------------

def test_hermes_text_sanitize_flag_default_on(monkeypatch):
    monkeypatch.delenv("JARVIS_HERMES_TEXT_SANITIZE_ENABLED", raising=False)
    assert strip_ansi("\x1b[31mred\x1b[0m") == "red"
    monkeypatch.setenv("JARVIS_HERMES_TEXT_SANITIZE_ENABLED", "0")
    with pytest.raises(HermesTextSanitizeDisabled):
        strip_ansi("\x1b[0m")


def test_paperclip_account_handle_flag_default_on(monkeypatch):
    monkeypatch.delenv("JARVIS_PAPERCLIP_ACCOUNT_HANDLE_ENABLED", raising=False)
    assert to_account_handle("acct-42") == "acct-42"
    with pytest.raises(PaperclipAccountHandleDisabled):
        to_account_handle("acct-42", enabled=False)


# -- Hermes strip_ansi (upstream test semantics) ----------------------------

@pytest.mark.parametrize("raw,expected", [
    ("\x1b[0m", ""),                                  # SGR reset
    ("\x1b[38:2:255:0:0m", ""),                       # truecolor colon params
    ("\x1b[48:2:0:255:0m", ""),
    ("\x1b[?25h", ""), ("\x1b[?25l", ""),              # CSI private mode
    ("\x1b[0 q", ""), ("\x1b[2 q", ""), ("\x1b[6 q", ""),  # CSI intermediate
    ("\x1b]0;title\x07", ""),                         # OSC, BEL terminator
    ("\x1b]8;;https://example.com\x1b\\click\x1b]8;;\x1b\\", "click"),
    ("\x1b7", ""), ("\x1b8", ""),                      # DEC save/restore cursor
    ("\x1b=", ""), ("\x1b>", ""),                      # keypad modes
    ("\x1bD", ""), ("\x1bE", ""),                      # Fe index/newline
    ("\x1b(A", ""), ("\x1b(B", ""), ("\x1b(0", ""),    # nF charset selection
    ("\x1bP+q\x1b\\", ""),                             # DCS
    ("\x9b31m", ""), ("\x9b38;2;255;0;0m", ""),        # 8-bit CSI
    ("\x9c", ""), ("\x9d", ""), ("\x90", ""),          # 8-bit C1 standalone
    ("\x1b[32m#!/usr/bin/env python3\x1b[0m\nprint('hello')",
     "#!/usr/bin/env python3\nprint('hello')"),
    ("def foo(\x1b[33m):\x1b[0m\n    return 42", "def foo():\n    return 42"),
    ("normal text", "normal text"),
    ("", ""),
    ("arr[0] = arr[31]", "arr[0] = arr[31]"),
])
def test_strip_ansi(raw, expected):
    assert strip_ansi(raw, **E) == expected


# -- Hermes sanitize_display_text -------------------------------------------

def test_sanitize_empty():
    assert sanitize_display_text("", **E) == ""


def test_sanitize_codex_31494_fixture():
    raw = "_count_r\x1b[13;2:3uows\tindent\n\x00two\x7f"
    assert sanitize_display_text(raw, **E) == "_count_rows\tindent\ntwo"


def test_sanitize_mixed_escape_and_controls():
    raw = "hello \x1b[2J\x1b]0;pwned\x07 world \x9b31m red\x07"
    assert sanitize_display_text(raw, **E) == "hello  world  red"


def test_sanitize_cr_normalised_and_tab_kept():
    assert sanitize_display_text("a\r\nb\rc\td", **E) == "a\nb\nc\td"


# -- Hermes unicode tags / bidi / deep (documented behaviour) ---------------

def test_strip_unicode_tags_removes_smuggled_tags():
    hidden = "run" + "".join(chr(0xE0000 + ord(c)) for c in "ignore")
    assert strip_unicode_tags(hidden, **E) == "run"


def test_strip_unicode_tags_keeps_emoji_tag_sequence():
    scotland = "\U0001f3f4\U000e0067\U000e0062\U000e0073\U000e0063\U000e0074\U000e007f"
    assert strip_unicode_tags(scotland, **E) == scotland
    assert strip_unicode_tags("plain", **E) == "plain"


def test_strip_tool_metadata_text_removes_bidi_keeps_zwj():
    assert strip_tool_metadata_text("a\u202eb\u2066c", **E) == "abc"
    assert strip_tool_metadata_text("a\u200db", **E) == "a\u200db"


def test_strip_unicode_tags_deep_nested():
    tag = chr(0xE0069)
    value = {"k" + tag: ["v" + tag, ("t" + tag,), 3, None]}
    assert strip_unicode_tags_deep(value, **E) == {"k": ["v", ("t",), 3, None]}


# -- Paperclip to_account_handle (upstream test semantics) ------------------

@pytest.mark.parametrize("raw", [
    "a b", " acct-42", "acct-42 ", " acct-42 ", "\tacct-42\n",
    "", "a+b", "a:b", ".", "..", "-rf", "$(id)",
    "a/b", "a\\b", "a\x00b",
    "a" * (ACCOUNT_HANDLE_MAX_LENGTH + 1),
])
def test_account_handle_rejects(raw):
    assert to_account_handle(raw, **E) is None


def test_account_handle_accepts_plain_and_at_limit():
    assert to_account_handle("acct-42", **E) == "acct-42"
    at_limit = "a" * ACCOUNT_HANDLE_MAX_LENGTH
    assert to_account_handle(at_limit, **E) == at_limit


def test_account_handle_non_string_returns_none():
    assert to_account_handle(None, **E) is None
    assert to_account_handle(42, **E) is None


def test_accepted_handles_fit_secret_key_constraints():
    # Semantic carry-over of the upstream secret-schema case (see header).
    secret_key_re = re.compile(r"^[a-zA-Z0-9_.-]+$")
    for candidate in ["acct-42", "acct_42", "ACCT.42",
                      "a" * ACCOUNT_HANDLE_MAX_LENGTH]:
        handle = to_account_handle(candidate, **E)
        assert handle is not None
        assert secret_key_re.match(handle)
        assert len(handle) <= 120
