"""glob-check-b 2026-12-27: glob judgement residual shapes.

Pattern-side Windows alias spellings (trailing dot/space, ADS) did
not protect the same file the relpath side already normalised;
NFC/NFD spellings split one visual name; invisible/control/secret
shapes read unprotected instead of garbage-protected; drive/UNC/
tilde relpaths bypassed; segment/pattern counts were unbounded
(500 segments x 200 patterns ~1.6s); the literal-name authority
accepted slash/traversal names so a cleanup pattern could leave
its directory; and the restic restore reconciliation used a
manifest basename as a glob pattern, matching a sibling instead
of the literal file.
"""
from __future__ import annotations

import unicodedata

from src.common.path_glob import protected_path_match as match
from src.common.path_value import (
    glob_pattern_or_none,
    glob_relpath_or_none,
    literal_glob_pattern_or_none,
)

SECRET = "sk-" + "a" * 40


def test_pattern_alias_spellings_protect_same_file():
    assert match("data/state.db", ["data/state.db."]) is True
    assert match("data/state.db", ["data /state.db"]) is True
    assert match("data/state.db", ["data/state.db:ads"]) is True
    assert match("data/state.db", ["data./state.db"]) is True
    assert match("data/cert.pem", ["*.pem."]) is True
    # legit patterns still judge normally
    assert match("data/state.db", ["data/*.db"]) is True
    assert match("src/state.db", ["data/*.db"]) is False


def test_nfc_nfd_spellings_match():
    nfc = "caf\u00e9/x.db"
    nfd = unicodedata.normalize("NFD", nfc)
    assert match(nfc, [nfd]) is True
    assert match(nfd, [nfc]) is True


def test_invisible_control_secret_shapes_read_protected():
    assert match("da\u200bta/state.db", ["data/*"]) is True
    assert match("data/state.db", ["da\u200bta/*"]) is True
    assert match("data/state.db", ["data/state\x01.db"]) is True
    assert glob_pattern_or_none(SECRET) is None
    assert glob_relpath_or_none(SECRET) is None
    assert glob_pattern_or_none("data/*.db") == "data/*.db"
    assert glob_relpath_or_none("data/state.db") == "data/state.db"


def test_absolute_drive_unc_tilde_relpaths_read_protected():
    assert match("C:/data/state.db", ["data/*"]) is True
    assert match("//host/data/state.db", ["data/*"]) is True
    assert match("~/data/state.db", ["data/*"]) is True
    assert match("/etc/passwd", ["data/*"]) is True
    assert match("data/state.db", ["C:/data/*"]) is True


def test_segment_and_pattern_counts_bounded():
    deep = "/".join(["a"] * 200) + "/x.db"
    assert match(deep, ["b/*"]) is True
    assert match("data/x.db", ["b/*"] * 2000) is True
    assert match("data/x.db", ["/".join(["b"] * 200)]) is True


def test_literal_name_must_be_one_component():
    assert literal_glob_pattern_or_none("a/b", ".*.tmp") is None
    assert literal_glob_pattern_or_none("../evil", ".*.tmp") is None
    assert literal_glob_pattern_or_none("a\\b", ".*.tmp") is None
    assert literal_glob_pattern_or_none("a:b", ".*.tmp") is None
    assert literal_glob_pattern_or_none("a.", ".*.tmp") is None
    assert literal_glob_pattern_or_none("CON", ".*.tmp") is None
    # literal glob chars in a real component still escape and match
    assert literal_glob_pattern_or_none("a[1].db", ".*.tmp") is not None
    assert literal_glob_pattern_or_none("key*", ".migrating.*") is not None


def test_restic_basename_lookup_is_literal(tmp_path):
    # The reconciliation fallback must find the literal file, not a
    # sibling the basename pattern happens to expand onto.
    import inspect

    from src.backup import restic_engine

    source = inspect.getsource(restic_engine)
    assert "rglob(Path(rel).name)" not in source
    pattern = literal_glob_pattern_or_none("a[1].txt", "")
    assert pattern is not None
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "a1.txt").write_text("sibling")
    assert list(tmp_path.rglob(pattern)) == []
    (tmp_path / "sub" / "a[1].txt").write_text("own")
    hits = list(tmp_path.rglob(pattern))
    assert [p.name for p in hits] == ["a[1].txt"]
