"""match-check 2026-12-28: match residual new shapes.

Probe-proved (temp only): brace/partial-globstar/collating-class
patterns written to protect silently matched nothing, POSIX
classes were ADS-truncated at their colon, 8.3 short names and
reserved-device+extension spellings named the protected file
unprotected, repeated globstar tails left the base itself
unprotected, encoded/shadow-separator/env-expansion spellings
read unprotected, and brace-expanded curl words escaped the
upload-flag owner match.  Prose/real names keep matching.
"""
from src.common.path_glob import protected_path_match as match
from src.common.path_value import glob_pattern_or_none, glob_relpath_or_none
from src.common.validation_value import protected_basename_hit as hit
from src.computer.terminal.detection.patterns import (
    _word_may_run_curl_or_wget as may_curl,
)


def test_brace_partial_globstar_and_class_shapes_fail_closed():
    assert match("secret.pem", ["*.{pem,key}"])
    assert match("other/x", ["{data,other}/x"])
    assert match("data/m", ["data/{a..z}"])
    assert match("data/x.pem", ["**.pem"])
    assert match("a/secret", ["**secret"])
    assert match("data/a/x.txt", ["data/**.txt"])
    assert match("data/ch", ["data/[[.ch.]]"])
    assert match("data/x", ["data/[[=x=]]"])
    assert match("data/5", ["data/[[:^alpha:]]"])
    assert match("data/y", ["data/[a-z&&[^x]]"])
    assert match("data/]", ["data/[\\]]"])
    assert match("data/-", ["data/[\\-a]"])
    # POSIX classes really match (colon is not an ADS split here).
    assert match("data/x", ["data/[[:alpha:]]"])
    assert not match("data/5", ["data/[[:alpha:]]"])
    assert match("data/5", ["data/[[:digit:]]"])
    assert not match("data/x", ["data/[[:digit:]]"])
    assert match("data/5", ["data/[[:alpha:]0-9]"])
    assert not match("data/-", ["data/[[:alpha:]0-9]"])
    # Literal braces / whole-segment globstar keep working.
    assert match("data/{x}", ["data/{x}"])
    assert not match("data/x", ["data/{x}"])
    assert match("data/a/b", ["data/**"])
    assert not match("other/x", ["data/**"])


def test_short_name_and_reserved_device_aliases():
    assert match("DATASE~1/secret", ["data-secrets/**"])
    assert match("data-secrets/secret", ["DATASE~1/**"])
    assert match("LONGFI~1.PEM", ["longfile.pem"])
    assert match("PROGRA~1/x", ["Program Files/**"])
    assert match("con.txt", ["con"])
    assert match("con", ["con.txt"])
    assert match("com1.txt/x", ["com1/**"])
    assert match("nul.txt", ["nul"])
    assert not match("data/x", ["other-secrets/**"])
    assert not match("conference.txt", ["con"])
    assert hit("DATASE~1", ["data-secrets"])
    assert hit("data-secrets", ["DATASE~1"])
    assert hit("con.txt", ["con"])
    assert hit("con", ["con.txt"])
    assert not hit("conference.txt", ["con"])


def test_globstar_tail_protects_base_itself():
    assert match("data", ["data/**"])
    assert match("data", ["data/**/**"])
    assert match("data", ["data/***"])
    assert match("data/x", ["data/**/**"])
    assert not match("other", ["data/**/**"])


def test_encoded_shadow_separator_env_shapes_refuse():
    for shape in ("%64ata/x", "data%2fx", "&#100;ata/x",
                  "data\u2215x", "data\u29f5x", "data\u2044x",
                  "$HOME/x", "${HOME}/x", "%USERPROFILE%/x"):
        assert glob_relpath_or_none(shape) is None, shape
        assert match(shape, ["data/**"]), shape
    for shape in ("%64ata/**", "data\u2215**", "$HOME/**"):
        assert glob_pattern_or_none(shape) is None, shape
        assert match("data/x", [shape]), shape
    # Real percent / dollar names keep.
    assert glob_relpath_or_none("100%_done.txt") == "100%_done.txt"
    assert glob_relpath_or_none("price$5.txt") == "price$5.txt"
    assert not match("100%_done.txt", ["data/**"])


def test_basename_brace_and_posix_patterns_hit():
    assert hit("secret.pem", ["*.{pem,key}"])
    assert hit("x", ["[[:alpha:]]"])
    assert not hit("5", ["[[:alpha:]]"])
    assert hit("5", ["[[:digit:]]"])
    assert not hit("x", ["[[:digit:]]"])
    assert hit("x.pem", ["*.pem"])
    assert not hit("x.txt", ["*.pem"])


def test_brace_expanded_curl_word_matches():
    assert may_curl("{curl,wget}")
    assert may_curl("c{u,}rl")
    assert may_curl("/usr/bin/{curl,wget}")
    assert may_curl("cur[[:alpha:]]")
    assert may_curl("cur[^x]")
    assert may_curl("\uff43url")
    assert may_curl("curl.")
    assert may_curl("curl:ads")
    assert not may_curl("cur{l}")
    assert not may_curl("con")
    assert not may_curl("curlish")
