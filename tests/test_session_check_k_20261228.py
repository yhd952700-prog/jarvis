"""Session check k: windows-alias id, command secret, shadow keys."""
from src.common.session_value import (
    lifecycle_verdict_or_none, session_command_or_none,
    session_id_or_none, session_params_or_none,
    session_preview_or_none,
)

SECRET = "sk-" + "a" * 32


def test_windows_alias_session_ids_refused():
    for bad in ("CON", "con.txt", "COM1", "lpt9", "nul", "con:x",
                "alice.", "alice.."):
        assert session_id_or_none(bad) is None, bad
    assert session_id_or_none("term_abc-1.2:3") == "term_abc-1.2:3"
    assert session_id_or_none("console-1") == "console-1"
    assert session_id_or_none("贾维斯-a1") == "贾维斯-a1"


def test_command_secret_argv_refused():
    assert session_command_or_none(["run", SECRET]) is None
    assert session_command_or_none(
        ["curl", "Authorization:", "Bearer", "a" * 32]) is None
    assert session_command_or_none(
        ["agent", "--password-prompt"]) == (
        "agent", "--password-prompt")
    assert session_command_or_none(["agent", "--flag"]) == (
        "agent", "--flag")


def test_params_homoglyph_shadow_key_refused():
    assert session_params_or_none(
        {"alice": 1, "\u0430lice": 2}) is None
    assert session_params_or_none(
        {"x": {"alice": 1, "\u0430lice": 2}}) is None
    # Pure non-Latin key is a real key, not a shadow.
    assert session_params_or_none({"\u0430\u043d\u043d\u0430": 1}) == {
        "\u0430\u043d\u043d\u0430": 1}
    assert session_params_or_none({"alice": 1}) == {"alice": 1}


def test_lifecycle_source_reserved_homoglyph_refused():
    for bad in ("\u0430dmin", "null", "none", "global_legacy"):
        assert lifecycle_verdict_or_none(
            "enabled", {"action": "raise", "source": bad}) is None, bad
    assert lifecycle_verdict_or_none(
        "enabled", {"action": "raise", "source": "admin"}) == {
        "action": "raise", "source": "admin"}


def test_preview_line_paragraph_separators_refused():
    assert session_preview_or_none("hi\u2028evil") is None
    assert session_preview_or_none("hi\u2029evil") is None
    assert session_preview_or_none("hello world") == "hello world"
