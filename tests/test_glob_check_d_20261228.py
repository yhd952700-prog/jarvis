"""glob-check-d 2026-12-28: residual glob shapes fail closed.

Probe-proved: negation/extglob/malformed-class protected patterns
silently read unprotected; character-class wildcard basenames
(``[m]aster.key``) bypassed protected-basename judgement;
fullwidth/homoglyph/invisible/NFD shadow basenames read clean;
evil str/list hooks crashed validation judgement; bare-string /
None / unbounded protected containers read clean or crashed.
"""
import pytest

from src.common.brace_expand import BraceExpandError, expand_brace_word
from src.common.cache_value import redis_glob_literal
from src.common.path_glob import protected_path_match
from src.common.validation_value import (
    dangerous_flag,
    program_basename,
    protected_basename_hit,
)


class EvilStr(str):
    def strip(self, *a):
        raise RuntimeError("strip hook")

    def lower(self):
        raise RuntimeError("lower hook")


class EvilList(list):
    def __iter__(self):
        raise RuntimeError("iter hook")


def test_negation_extglob_malformed_patterns_read_protected():
    for pat in ("!data/**", "!data/x", "+(data)/**", "@(data)/**",
                "*(data)/**", "?(data)/**", "!(data)/**",
                "data/[a-", "data/[]", "data/[z-a]", "data/[["):
        assert protected_path_match("data/x", [pat]) is True, pat
    # valid class negation / ranges keep working
    assert protected_path_match("data/y", ["data/[!x]"]) is True
    assert protected_path_match("data/x", ["data/[!x]"]) is False
    assert protected_path_match("data/x", ["data/[a-z]"]) is True
    assert protected_path_match("other/x", ["data/**"]) is False


def test_character_class_wildcard_basename_hits():
    assert protected_basename_hit("[m]aster.key", ["master.key"]) is True
    assert protected_basename_hit("master.[k]ey", ["master.key"]) is True
    assert protected_basename_hit("[!x]aster.key", ["master.key"]) is True
    assert protected_basename_hit("[a]bc.key", ["master.key"]) is False


def test_shadow_basename_one_identity():
    assert protected_basename_hit("ｍaster.key", ["master.key"]) is True
    assert protected_basename_hit("master.key", ["ｍaster.key"]) is True
    assert protected_basename_hit("ＭＡＳＴＥＲ.key", ["master.key"]) is True
    assert protected_basename_hit("café.key", ["café.key"]) is True
    # homoglyph / invisible shadow shapes refuse (read hit)
    assert protected_basename_hit("mаster.key", ["master.key"]) is True
    assert protected_basename_hit("master​.key", ["master.key"]) is True
    assert protected_basename_hit("café.key", ["master.key"]) is False


def test_evil_and_garbage_containers_fail_closed():
    assert protected_basename_hit(EvilStr("master.key"), ["master.key"]) is True
    assert protected_basename_hit("master.key", EvilList(["master.key"])) is True
    assert protected_basename_hit("master.key", "master.key") is True
    assert protected_basename_hit("master.key", None) is True
    assert protected_basename_hit("master.key", [123]) is True
    assert protected_basename_hit("master.key", ["x"] * 2000) is True
    assert protected_basename_hit("other.key", ["master.key"]) is False
    assert dangerous_flag(EvilStr("--force"), []) is True
    assert dangerous_flag("--force", None) is True
    assert dangerous_flag("--safe", ["--force"]) is False
    assert program_basename(EvilStr("rm")) == ""
    assert program_basename("/bin/rm") == "rm"


def test_brace_and_redis_exact_text():
    with pytest.raises(BraceExpandError):
        expand_brace_word(EvilStr("{a,b}"))
    assert expand_brace_word("{a,b}") == ["a", "b"]
    with pytest.raises(TypeError):
        redis_glob_literal(EvilStr("a*"))
    with pytest.raises(TypeError):
        redis_glob_literal(None)
    assert redis_glob_literal("a*b") == "a\\*b"
