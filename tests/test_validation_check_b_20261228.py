"""validation-check-b guards: residual shadow/evil shapes fail closed."""
import pytest

from src.common.validation_value import (
    dangerous_flag,
    judged_enabled,
    judged_text,
    program_basename,
    protected_basename_hit,
)


class EvilStr(str):
    def __new__(cls):
        return super().__new__(cls, "x")

    def __eq__(self, other):
        raise RuntimeError("hook")

    __hash__ = str.__hash__


def test_judged_text_exact_and_enabled_default_judged():
    assert judged_text("café") == "café"
    with pytest.raises(TypeError):
        judged_text(EvilStr())
    assert judged_enabled(None, True) is True
    with pytest.raises(TypeError):
        judged_enabled(None, "false")


def test_program_basename_shadow_windows_aliases():
    assert program_basename("del.exe.") == "del"
    assert program_basename("del.exe:ads") == "del"
    assert program_basename("ｄｅｌ．ｅｘｅ") == "del"
    assert program_basename("dеl.exe") == "del"  # Cyrillic е
    assert program_basename("setup.msi") == "setup.msi"
    assert program_basename("café.exe") == "cafe"  # canonical fold


def test_dangerous_flag_shadow_fails_closed():
    assert dangerous_flag("--force", []) is True
    assert dangerous_flag("--for\u200bce", []) is True
    assert dangerous_flag("––force", []) is True
    assert dangerous_flag("--verbose", []) is False


def test_protected_basename_path_and_83_alias():
    protected = ["master.key"]
    assert protected_basename_hit("secrets\\master.key", protected) is True
    assert protected_basename_hit("master.key", ["secrets/master.key"]) is True
    assert protected_basename_hit("MASTER~1.KEY", protected) is True
    assert protected_basename_hit("notes.txt", protected) is False
