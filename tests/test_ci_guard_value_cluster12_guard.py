"""Evil Path/scalar subclasses must fail closed, never crash.

Exact-type guards covered str/dict/int/list subclasses, but a
PosixPath subclass with raising __fspath__/__str__ crashed every
Any-typed path face that trusted isinstance(os.PathLike), and
Decimal/date/UUID subclasses crashed ent_plain.  Only exact
str / exact pathlib paths / exact scalars are judged now.
"""
import datetime
import decimal
import pathlib
import uuid

import pytest

from src.common.anchor_value import bytes_or_none
from src.common.boot_value import judged_root
from src.common.compat_value import judged_dir_path
from src.common.confirm_value import db_path_or_none
from src.common.content_value import content_path_or_none
from src.common.database_value import db_path_or_none as db_path2
from src.common.diagnostics_value import judged_path_input
from src.common.enterprise_value import ent_plain
from src.common.exit_value import exit_path_or_none
from src.common.golden_value import golden_store_path
from src.common.icon_value import png_file_valid
from src.common.ingest_value import judged_ingest_source
from src.common.microsoft_value import ms_path_or_raise
from src.common.migration_value import sqlite_ro_uri
from src.common.observe_value import path_text
from src.common.patch_value import path_or_none
from src.common.prune_value import is_regular_file_no_follow
from src.common.radar_value import judged_store_path
from src.common.shortcut_value import shortcut_path_or_none
from src.common.stop_value import root_or_none
from src.common.uninstall_value import uninstall_path_text


class _Boom(Exception):
    pass


class _EvilPath(pathlib.PosixPath):
    def __fspath__(self):
        raise _Boom

    def __str__(self):
        raise _Boom


class _EvilDecimal(decimal.Decimal):
    def __str__(self):
        raise _Boom


class _EvilDate(datetime.date):
    def isoformat(self, *args, **kwargs):
        raise _Boom


class _EvilUUID(uuid.UUID):
    def __str__(self):
        raise _Boom


class _EvilBytearray(bytearray):
    def __bool__(self):
        raise _Boom

    def __len__(self):
        raise _Boom


_NONE_FACES = [
    judged_root, judged_dir_path, db_path_or_none,
    content_path_or_none, db_path2, judged_path_input,
    exit_path_or_none, judged_ingest_source, path_text,
    path_or_none, judged_store_path, shortcut_path_or_none,
    root_or_none, uninstall_path_text,
]


def test_evil_path_subclass_fails_closed():
    evil = _EvilPath("/tmp/x")
    for face in _NONE_FACES:
        assert face(evil) is None, face.__name__
    assert png_file_valid(evil) is False
    assert is_regular_file_no_follow(evil) is False
    with pytest.raises((TypeError, ValueError)):
        golden_store_path(evil)
    with pytest.raises(ValueError):
        ms_path_or_raise(evil)
    assert ent_plain(_EvilDecimal("5")) is None
    assert ent_plain(_EvilDate(2026, 1, 1)) is None
    assert ent_plain(_EvilUUID(int=5)) is None
    assert bytes_or_none(_EvilBytearray(b"ab")) is None
    # Exact-copy boundary: evil bytearray reads as its real bytes.
    assert sqlite_ro_uri(_EvilBytearray(b"/tmp/x.db")) == \
        "file:/tmp/x.db?mode=ro"


def test_benign_exact_values_kept():
    path = pathlib.Path("/tmp/x")
    assert judged_root(path) == path
    assert judged_root("/tmp/x") == path
    assert db_path_or_none(path) == "/tmp/x"
    assert golden_store_path(path) == "/tmp/x"
    assert ms_path_or_raise(path) == "/tmp/x"
    assert path_text(path) == "/tmp/x"
    assert is_regular_file_no_follow(pathlib.Path(__file__)) is True
    assert ent_plain(decimal.Decimal("5")) == "5"
    assert ent_plain(datetime.date(2026, 1, 1)) == "2026-01-01"
    assert ent_plain(uuid.UUID(int=5)) == \
        "00000000-0000-0000-0000-000000000005"
    assert ent_plain(5) == 5
    assert ent_plain("alice") == "alice"
    assert bytes_or_none(bytearray(b"ab")) == b"ab"
    assert sqlite_ro_uri("/tmp/x.db") == "file:/tmp/x.db?mode=ro"
