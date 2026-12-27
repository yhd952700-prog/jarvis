"""atomic-check 2026-12-27 guards: residual shapes fail closed.

Probes (temp dirs only) proved: atomic_write_json/save_json_state/
save_principals_store/mixin wrote NaN/Infinity (invalid JSON),
trailing_newline="false" added a newline, evil str/dict/PathLike/
exception hooks crashed echoing their text, duplicate JSON keys
silently overwrote rows in load/principals/mixin, reads were
unbounded, garbage principal/factory/lock crashed raw, orphan
cleanup deleted a user's ``store.json.backup.tmp``, and a symlinked
lock path wrote a placeholder byte into its target.
"""
from __future__ import annotations

import os
import threading
import time
from pathlib import Path

import pytest

from src.common import atomic_write as aw

SECRET = "SECRET-XYZ"


class EvilStr(str):
    def __str__(self):
        raise RuntimeError(SECRET)

    __repr__ = __str__


class EvilDict(dict):
    def items(self):
        raise RuntimeError(SECRET)

    def keys(self):
        raise RuntimeError(SECRET)


class EvilPath(os.PathLike):
    def __fspath__(self):
        raise RuntimeError(SECRET)


class EvilExc(OSError):
    def __str__(self):
        raise RuntimeError(SECRET)


def test_json_writes_are_strict_and_flags_exact(tmp_path: Path) -> None:
    target = tmp_path / "a.json"
    target.write_text("old", encoding="utf-8")
    for payload in ({"x": float("nan")}, {"x": float("inf")},
                    EvilDict(x=1), {"x": {1: "non-str key"}},
                    {"x": "bad\ud800"}):
        with pytest.raises(ValueError) as caught:
            aw.atomic_write_json(target, payload)
        assert SECRET not in str(caught.value)
        assert target.read_text(encoding="utf-8") == "old"
    aw.atomic_write_json(target, {"x": 1}, trailing_newline="false")
    assert not target.read_text(encoding="utf-8").endswith("\n")
    aw.atomic_write_json(target, {"x": 1}, trailing_newline=True)
    assert target.read_text(encoding="utf-8").endswith("\n")
    with pytest.raises(ValueError):
        aw.save_json_state(tmp_path / "s.json", {"x": float("inf")},
                           lock=threading.Lock(), description="t")
    with pytest.raises(ValueError):
        aw.save_principals_store(
            tmp_path / "p.json", {"principals": {"a": {"x": float("nan")}}})


def test_write_shapes_judged_neutral(tmp_path: Path) -> None:
    target = tmp_path / "f.bin"
    target.write_bytes(b"old")
    for path, data in ((target, "text"), (target, 123),
                       ({"api_key": SECRET}, b"x"), (EvilPath(), b"x"),
                       (EvilStr(str(target)), b"x"), ("", b"x"),
                       (str(tmp_path) + "/x\x00" + SECRET, b"x")):
        with pytest.raises((ValueError, TypeError)) as caught:
            aw.atomic_write_bytes(path, data)  # type: ignore[arg-type]
        assert SECRET not in str(caught.value)
    assert target.read_bytes() == b"old"
    aw.atomic_write_bytes(target, bytearray(b"hi"))
    assert target.read_bytes() == b"hi"
    with pytest.raises(ValueError):
        aw.atomic_write_text(target, {"api_key": SECRET})  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        aw.atomic_write_text(target, EvilStr("hi"))
    with pytest.raises(ValueError) as caught:
        aw.atomic_write_text(target, "ok\ud800" + SECRET)
    assert SECRET not in str(caught.value)
    with pytest.raises(ValueError):
        aw.atomic_write_text(target, "hi", encoding={"api_key": SECRET})  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        aw.atomic_write_text(target, "hi", encoding="utf-7")


def test_orphan_cleanup_only_mkstemp_shape_and_mode_kept(tmp_path: Path) -> None:
    target = tmp_path / "store.json"
    target.write_text("old", encoding="utf-8")
    target.chmod(0o644)
    user = tmp_path / "store.json.backup.tmp"
    user.write_text("USER DATA", encoding="utf-8")
    orphan = tmp_path / "store.json.ab12CD34.tmp"
    orphan.write_text("orphan", encoding="utf-8")
    old = time.time() - 1000
    os.utime(user, (old, old))
    os.utime(orphan, (old, old))
    aw.atomic_write_text(target, "new")
    assert user.read_text(encoding="utf-8") == "USER DATA"
    assert not orphan.exists()
    assert (target.stat().st_mode & 0o777) == 0o644


def test_lock_symlink_refused_and_garbage_lock_neutral(tmp_path: Path) -> None:
    victim = tmp_path / "victim.txt"
    victim.write_bytes(b"")
    link = tmp_path / "x.lock"
    link.symlink_to(victim)
    with pytest.raises((ValueError, OSError)):
        with aw.exclusive_file_lock(link, timeout=1):
            pass
    assert victim.read_bytes() == b""
    with pytest.raises(ValueError):
        aw.save_json_state(tmp_path / "s.json", {"x": 1},
                           lock="nope", description="t")  # type: ignore[arg-type]
    with pytest.raises(ValueError) as caught:
        aw.save_json_state({"api_key": SECRET}, {"x": 1},  # type: ignore[arg-type]
                           lock=threading.Lock(), description="t")
    assert SECRET not in str(caught.value)
    assert not [p for p in tmp_path.iterdir() if SECRET in p.name]


def test_loads_reject_duplicates_constants_and_unbounded(tmp_path: Path) -> None:
    dup = tmp_path / "dup.json"
    dup.write_text('{"a":1,"a":2}', encoding="utf-8")
    assert aw.load_json_state(dup, lambda: {"a": 0}) == {"a": 0}
    nan = tmp_path / "nan.json"
    nan.write_text('{"a":NaN}', encoding="utf-8")
    assert aw.load_json_state(nan, lambda: {"a": 0}) == {"a": 0}
    assert aw.load_json_state(dup, "nope") == {}  # type: ignore[arg-type]
    assert aw.load_json_state(dup, lambda: [1]) == {}  # type: ignore[arg-type]
    huge = tmp_path / "huge.json"
    huge.write_text('{"a":"' + "x" * (17 * 1024 * 1024) + '"}',
                    encoding="utf-8")
    assert aw.load_json_state(huge, lambda: {"a": 0}) == {"a": 0}
    with pytest.raises(ValueError):
        aw.read_text_with_retry({"api_key": SECRET})  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        aw.read_text_with_retry(dup, encoding=EvilStr("utf-8"))


def test_principals_and_mixin_judged(tmp_path: Path) -> None:
    store = tmp_path / "pr.json"
    store.write_text(
        '{"version":1,"principals":{"alice":{"x":1},"alice":{"x":2}}}',
        encoding="utf-8")
    with pytest.raises(RuntimeError):
        aw.load_principals_store(store, label="T", error_type=RuntimeError)
    store.write_text("{bad", encoding="utf-8")
    with pytest.raises(RuntimeError) as caught:
        aw.load_principals_store(store, label=EvilStr("T"),
                                 error_type=RuntimeError)
    assert SECRET not in str(caught.value)
    with pytest.raises(ValueError):
        aw.put_principal_record(tmp_path / "pr2.json",
                                {"api_key": SECRET}, {"x": 1},  # type: ignore[arg-type]
                                label="T", error_type=RuntimeError)
    assert not (tmp_path / "pr2.json").exists()
    with pytest.raises(ValueError):
        aw.get_principal_record(tmp_path / "pr2.json", ["x"], {},  # type: ignore[arg-type]
                                label="T", error_type=RuntimeError)

    class Store(aw.JsonDocumentStoreMixin):
        VERSION = 1
        _document_key = "items"
        _document_empty_value = list
        _document_label = "L"
        _document_shape = "items"
        _document_error = RuntimeError

        def __init__(self, path):
            self.path = path

    doc = tmp_path / "doc.json"
    doc.write_text('{"version":1,"items":[],"items":[1]}', encoding="utf-8")
    with pytest.raises(RuntimeError):
        Store(str(doc))._load_document()
    with pytest.raises(RuntimeError):
        Store(str(doc))._write_document({"items": [float("nan")]})
    with pytest.raises(RuntimeError):
        Store({"api_key": SECRET})._load_document()  # type: ignore[arg-type]


def test_failure_describe_never_runs_evil_hooks(tmp_path: Path) -> None:
    text = aw.describe_storage_failure(EvilExc("x"), tmp_path / "x")
    assert SECRET not in text
    assert aw.is_storage_failure(EvilExc("x")) in (True, False)
    assert aw.is_database_busy(EvilExc("x")) is False
    with pytest.raises(ValueError):
        aw.describe_storage_failure(OSError(28, "full"),
                                    {"api_key": SECRET})  # type: ignore[arg-type]
    assert aw.volume_is_read_only(EvilPath()) is False
    aw.ensure_writable_directory(tmp_path, purpose={"api_key": SECRET})  # type: ignore[arg-type]
