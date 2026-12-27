"""validation-check 20261226 guards: text_sanitize + host validate."""
import pytest

from src.ai.host_command.validate import classify_big_action, validate_command
from src.integrations.hermes import text_sanitize as ts

E = {"enabled": True}
ROOTS = [r"C:\allowed"]


def test_text_shape_judged():
    for bad in (None, b"abc", 123, ["x"]):
        with pytest.raises(TypeError):
            ts.strip_ansi(bad, **E)
        with pytest.raises(TypeError):
            ts.sanitize_display_text(bad, **E)
        with pytest.raises(TypeError):
            ts.strip_unicode_tags(bad, **E)


def test_enabled_flag_judged():
    for bad in ("false", "true", 1, 0):
        with pytest.raises(TypeError):
            ts.strip_ansi("x", enabled=bad)


def test_deep_set_collision_cycle():
    assert ts.strip_unicode_tags_deep({"a\U000e0041"}, **E) == {"a"}
    with pytest.raises(ValueError):
        ts.strip_unicode_tags_deep({"a\U000e0041": 1, "a": 2}, **E)
    cyc = []
    cyc.append(cyc)
    with pytest.raises(ValueError):
        ts.strip_unicode_tags_deep(cyc, **E)


def test_classify_path_and_wrappers():
    assert classify_big_action(r"C:\Windows\System32\del.exe C:\x\y.txt") == "delete"
    assert classify_big_action("/bin/rm -rf /tmp/x") == "delete"
    assert classify_big_action("cmd /c del x.txt") == "delete"
    assert classify_big_action("powershell -c Remove-Item x") == "delete"
    assert classify_big_action("python -m pip install requests") == "install"
    assert classify_big_action("uv pip install requests") == "install"
    assert classify_big_action(r"C:\tools\pip.exe install x") == "install"
    assert classify_big_action("git status") is None


def test_validate_protected_variants():
    for cmd in (r"tool C:\allowed\master.key.", r"tool C:\allowed\master.key:ads",
                r"tool C:\allowed\master.*", r"tool C:\allowed\*.key"):
        rep = validate_command(cmd, allowed_roots=ROOTS)
        assert rep.ok is False, cmd


def test_validate_dangerous_long_flags():
    for cmd in (r"rm --recursive C:\allowed\x", r"tool --force=true C:\allowed\x"):
        rep = validate_command(cmd, allowed_roots=ROOTS)
        assert rep.needs_approval is True, cmd
