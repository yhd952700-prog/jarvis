"""atomic-check-c guards: residual shapes fail closed.

Probes (temp dirs only) proved: secret/bidi/invisible principal
and label text rode into stores and error messages, padded
principal spellings split one identity into two rows, exception
text echoed secret/bidi and joined unbounded args before the
500-char slice, an evil str errno name ran its eq hook, Windows
alias/reserved file names (trailing dot/space, ADS colon, CON)
passed path judgement, orphan cleanup matched an empty target,
JSON payload/loads accepted unbounded strings, a decode error
surfaced raw, and fsync_directory silently skipped trailing-
slash/root directories.
"""
from __future__ import annotations

import pytest

from src.common import atomic_write as aw
from src.common.atomic_value import (
    atomic_path_or_none,
    encoding_or_none,
    exc_errno_or_none,
    exc_text_or_empty,
    is_orphan_temp_name,
    json_payload_text_or_none,
    label_or_default,
    principal_or_none,
    strict_json_loads,
)

SECRET = "sk-" + "A" * 40


def test_principal_label_secret_invisible_padding():
    assert principal_or_none(SECRET) is None
    assert principal_or_none("alice\u202e") is None
    assert principal_or_none("alice\u034f") is None
    assert principal_or_none("alice\ufe0f") is None
    assert principal_or_none(" alice ") == "alice"
    # Legit joiners in names stay.
    assert principal_or_none("a\u200cb") == "a\u200cb"
    assert label_or_default(SECRET, "记录") == "记录"
    assert label_or_default("x\u202e", "记录") == "记录"
    assert label_or_default(None, SECRET) == ""
    assert label_or_default(None, 123) == ""
    assert label_or_default("TOTP 记录", "x") == "TOTP 记录"
    assert encoding_or_none("utf-8" + " " * 100000) is None
    assert encoding_or_none("UTF-8") == "utf-8"


def test_principals_padded_duplicate_rows_fail_closed(tmp_path):
    target = tmp_path / "p.json"
    target.write_text(
        '{"version":1,"principals":{"alice":{"x":1}," alice":{"x":2}}}')
    with pytest.raises(RuntimeError):
        aw.load_principals_store(
            target, label="T", error_type=RuntimeError)
    with pytest.raises(ValueError):
        aw.save_principals_store(
            tmp_path / "q.json",
            {"version": 1, "principals": {" alice": {"x": 1}}})
    # Canonical write/read still works, padded lookup folds.
    aw.put_principal_record(
        tmp_path / "r.json", " alice ", {"x": 1},
        label="T", error_type=RuntimeError)
    assert aw.get_principal_record(
        tmp_path / "r.json", "alice", {"x": 0},
        label="T", error_type=RuntimeError) == {"x": 1}


def test_exc_text_secret_bidi_bounded_and_errno_name_exact(tmp_path):
    assert SECRET not in exc_text_or_empty(OSError(SECRET + " boom"))
    assert "\u202e" not in exc_text_or_empty(OSError("a\u202eb"))
    assert exc_text_or_empty(OSError("disk full")) == "disk full"
    assert len(exc_text_or_empty(
        OSError("x" * 2000000, "y" * 2000000))) <= 500
    assert SECRET not in aw.describe_storage_failure(
        OSError(SECRET), tmp_path / "x.json")

    class EvilStr(str):
        def __eq__(self, other):
            raise RuntimeError(SECRET)

        __hash__ = str.__hash__

    assert exc_errno_or_none(OSError(28, "full"), EvilStr("errno")) is None
    assert exc_errno_or_none(OSError(28, "full"), "errno") == 28


def test_windows_alias_reserved_and_orphan_target():
    for bad in ("a/store.json.", "a/store.json ", "a/store.json:ads",
                "a/CON.json", "a/NUL", "a/com1.txt", "a/lpt9"):
        assert atomic_path_or_none(bad) is None, bad
    assert atomic_path_or_none("a/store.json") is not None
    assert atomic_path_or_none("a/console.json") is not None
    assert is_orphan_temp_name("", ".abcd1234.tmp") is False
    assert is_orphan_temp_name("a/b.json", "a/b.json.abcd1234.tmp") is False
    assert is_orphan_temp_name("b.json", "b.json.abcd1234.tmp") is True
    assert is_orphan_temp_name("b.json", "b.json.backup.tmp") is False


def test_json_unbounded_string_and_decode_neutral(tmp_path):
    huge = "x" * (32 * 1024 * 1024 + 1)
    assert json_payload_text_or_none({"a": huge}) is None
    assert strict_json_loads('{"a":"' + huge + '"}') == (False, None)
    assert strict_json_loads('{"a":"ok"}') == (True, {"a": "ok"})
    target = tmp_path / "s.json"
    target.write_bytes(b'{"a":"\xff"}')
    with pytest.raises(ValueError) as caught:
        aw.read_text_with_retry(target)
    assert "codec" not in str(caught.value)
    # fsync_directory accepts trailing-slash and root shapes.
    aw.fsync_directory(tmp_path)
    from pathlib import Path
    aw.fsync_directory(Path(str(tmp_path) + "/"))
    aw.fsync_directory(Path("/"))
