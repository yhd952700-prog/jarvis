"""glob-check 2026-12-27: literal filenames must not act as glob patterns.

Cleanup helpers built patterns from ``target.name`` unescaped, so a
target named ``a[1].db`` deleted the sibling ``a1.db.*.tmp`` and missed
its own orphans; ``key*`` deleted sibling key staging; the secret-store
cleanup ``rmtree``-d a sibling directory; and a trust-ring directory
named ``ring[1]`` loaded zero PEM keys.  Literal names are escaped via
the path_value sole authority; garbage reads fail-closed.
"""
from __future__ import annotations

import os
import time

from src.common.atomic_write import _cleanup_orphan_temps
from src.common.path_value import literal_glob_pattern_or_none
from src.kernels.audit.root_of_trust import KeyRing
from src.security.encryption import _cleanup_orphan_key_staging
from src.security.secret_store import _cleanup_orphan_store_staging

_PEM = (
    b"-----BEGIN PUBLIC KEY-----\n"
    b"MFkwEwYHKoZIzj0CAQYIKoZIzj0DAQcDQgAE\n"
    b"-----END PUBLIC KEY-----\n"
)


def test_literal_pattern_judgement():
    assert literal_glob_pattern_or_none("a[1].db", ".*.tmp") is not None
    assert literal_glob_pattern_or_none({"x": 1}, ".*.tmp") is None
    assert literal_glob_pattern_or_none("a" * 5000, ".*.tmp") is None
    assert literal_glob_pattern_or_none("ok", {"x": 1}) is None
    assert literal_glob_pattern_or_none("", ".*.tmp") is None


def test_atomic_cleanup_literal_name(tmp_path):
    own = tmp_path / "a[1].db.ab12CD34.tmp"
    sibling = tmp_path / "a1.db.ef56GH78.tmp"
    for f in (own, sibling):
        f.write_text("x")
        os.utime(f, (time.time() - 1000,) * 2)
    _cleanup_orphan_temps(tmp_path / "a[1].db")
    assert not own.exists()
    assert sibling.exists()


def test_key_staging_cleanup_literal_name(tmp_path):
    own = tmp_path / "key*.migrating.1"
    sibling = tmp_path / "keyXYZ.migrating.2"
    own.write_text("x")
    sibling.write_text("y")
    _cleanup_orphan_key_staging(tmp_path / "key*")
    assert not own.exists()
    assert sibling.exists()


def test_store_staging_cleanup_literal_name(tmp_path):
    own = tmp_path / "store[1].migrating.1"
    sibling = tmp_path / "store1.migrating.2"
    for d in (own, sibling):
        d.mkdir()
        (d / "k").write_text("x")
    _cleanup_orphan_store_staging(tmp_path / "store[1]")
    assert not own.exists()
    assert sibling.exists()


def test_keyring_directory_literal_name(tmp_path):
    ring = tmp_path / "ring[1]"
    ring.mkdir()
    (ring / "a.pem").write_bytes(_PEM)
    loaded = KeyRing.from_directory(str(ring))
    assert loaded.key_ids()
    assert loaded.get(loaded.key_ids()[0]) == _PEM
    # garbage directory shapes read empty, never crash or echo
    assert KeyRing.from_directory({"x": "secret"}).key_ids() == []
    assert KeyRing.from_directory("a" * 5000).key_ids() == []
