"""atomic-check-b guards: residual shapes fail closed.

Probes (temp dirs only) proved: principals store read a directory /
dangling symlink as an empty store, save_principals_store wrote
garbage rows + secret extra keys that bricked the next load,
strict_json_loads accepted 1e999 as inf (state resave then
bricked), json indent garbage rode into the file / huge indent
blew up, evil exception args/errno property hooks crashed echoing
secret, a fake threading.RLock spoof passed lock judgement, the
document mixin empty-factory equality hook ran, and bounded reads
hung forever opening a fifo.
"""
from __future__ import annotations

import os
import threading

import pytest

from src.common import atomic_write as aw
from src.common.atomic_value import (
    exc_errno_or_none,
    exc_text_or_empty,
    json_payload_text_or_none,
    lock_or_none,
    strict_json_loads,
)

SECRET = "SECRET-atomic-b"


def test_principals_nonfile_not_empty_and_save_shape_judged(tmp_path):
    (tmp_path / "dir").mkdir()
    with pytest.raises(RuntimeError):
        aw.load_principals_store(
            tmp_path / "dir", label="x", error_type=RuntimeError)
    os.symlink(tmp_path / "nope", tmp_path / "link.json")
    with pytest.raises(RuntimeError):
        aw.load_principals_store(
            tmp_path / "link.json", label="x", error_type=RuntimeError)
    # Nonexistent still reads empty.
    assert aw.load_principals_store(
        tmp_path / "absent.json", label="x",
        error_type=RuntimeError) == {"version": 1, "principals": {}}
    # Garbage save refused, zero write, no secret on disk.
    target = tmp_path / "p.json"
    for bad in (
        {"version": "x", "principals": {"a": 123}, "api_key": SECRET},
        {"version": 1, "principals": {"a": 123}},
        {"version": 1, "principals": {}, "api_key": SECRET},
        {"principals": {"bad\nname": {}}},
    ):
        with pytest.raises(ValueError):
            aw.save_principals_store(target, bad)
        assert not target.exists()
    aw.save_principals_store(
        target, {"version": 1, "principals": {"alice": {"k": 1}}})
    assert aw.load_principals_store(
        target, label="x", error_type=RuntimeError)[
            "principals"]["alice"] == {"k": 1}


def test_strict_json_overflow_and_indent_judged(tmp_path):
    assert strict_json_loads('{"a": 1e999}') == (False, None)
    assert strict_json_loads('{"a": -1e999}') == (False, None)
    assert strict_json_loads('{"a": 1e308}')[0] is True
    state = tmp_path / "s.json"
    state.write_text('{"a": 1e999}')
    assert aw.load_json_state(state, dict) == {}
    assert json_payload_text_or_none({"a": 1}, indent=SECRET) is None
    assert json_payload_text_or_none({"a": 1}, indent=100000) is None
    assert json_payload_text_or_none({"a": 1}, indent=True) is None
    assert json_payload_text_or_none({"a": 1}, indent=2) is not None
    assert json_payload_text_or_none({"a": 1}, indent=None) is not None


def test_evil_exception_hooks_never_run():
    class EvilExc(Exception):
        @property
        def args(self):  # noqa: D102
            raise RuntimeError(SECRET)

        @property
        def errno(self):  # noqa: D102
            raise RuntimeError(SECRET)

    assert SECRET not in exc_text_or_empty(EvilExc())
    assert exc_errno_or_none(EvilExc(), "errno") is None
    assert aw.is_storage_failure(EvilExc()) is False
    assert SECRET not in aw.describe_storage_failure(
        EvilExc(), "x.json")


def test_fake_rlock_spoof_rejected():
    class RLock:
        __module__ = "threading"

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    assert lock_or_none(RLock()) is None
    assert lock_or_none(threading.Lock()) is not None
    assert lock_or_none(threading.RLock()) is not None


def test_document_factory_identity_and_dangling(tmp_path):
    class EvilFactory:
        def __eq__(self, other):
            raise RuntimeError(SECRET)

        __hash__ = object.__hash__

    class Doc(aw.JsonDocumentStoreMixin):
        VERSION = 1
        _document_key = "items"
        _document_empty_value = EvilFactory()
        _document_label = "x"
        _document_shape = "s"

        def __init__(self, path):
            self.path = str(path)

    with pytest.raises(RuntimeError) as caught:
        Doc(tmp_path / "doc.json")._empty_document()
    assert SECRET not in str(caught.value)

    class GoodDoc(Doc):
        _document_empty_value = list

    os.symlink(tmp_path / "nope", tmp_path / "dangling.json")
    with pytest.raises(RuntimeError):
        GoodDoc(tmp_path / "dangling.json")._load_document()
    (tmp_path / "dir.json").mkdir()
    with pytest.raises(RuntimeError):
        GoodDoc(tmp_path / "dir.json")._load_document()
    assert GoodDoc(tmp_path / "absent.json")._load_document() == {
        "version": 1, "items": []}


@pytest.mark.skipif(os.name != "posix", reason="fifo is POSIX")
def test_bounded_reads_do_not_hang_on_fifo(tmp_path):
    fifo = tmp_path / "fifo"
    os.mkfifo(fifo)
    assert aw.load_json_state(fifo, dict) == {}
    with pytest.raises(OSError):
        aw.read_text_with_retry(fifo)
    with pytest.raises(RuntimeError):
        aw.load_principals_store(fifo, label="x", error_type=RuntimeError)


def test_orphan_cleanup_skips_symlink_candidate(tmp_path):
    import time

    outside = tmp_path / "outside.txt"
    outside.write_text("keep")
    link = tmp_path / "store.json.12345678.tmp"
    os.symlink(outside, link)
    old = time.time() - 1000
    os.utime(outside, (old, old))
    aw.atomic_write_bytes(tmp_path / "store.json", b"hi")
    assert link.is_symlink()
    assert outside.read_text() == "keep"
