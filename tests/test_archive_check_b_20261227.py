"""archive-check-b 20261227 guards: residual archive shapes fail closed."""
import io
import json
import zipfile

import pytest

from src.common.archive_value import (
    archive_relpath_or_none,
    judged_archive_cap_or_none,
    judged_archive_patterns_or_none,
    judged_archive_roots_or_none,
    package_marker_or_none,
)
from src.common.zip_value import (
    backup_label_or_none,
    declared_size_or_none,
    exact_text_or_none,
    member_key_or_none,
)
from src.upgrade.archive import (
    extract_zip_members,
    is_under,
    read_package_version,
    validate_release_zip,
)
from src.upgrade.errors import PackageValidationError

SECRET = "sk-proj-" + "A" * 32


def _zip(entries):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, data in entries:
            z.writestr(name, data)
    buf.seek(0)
    return zipfile.ZipFile(buf)


def _validate(entries, **kw):
    kw.setdefault("install_roots", ["src"])
    kw.setdefault("protected_prefixes", [])
    return validate_release_zip(_zip(entries), **kw)


def test_relpath_nfc_and_windows_installable_shapes():
    # NFC canonical form: one visual name, one identity.
    assert archive_relpath_or_none("src/cafe\u0301.txt") == \
        archive_relpath_or_none("src/caf\u00e9.txt")
    assert member_key_or_none("src/cafe\u0301.txt") == \
        member_key_or_none("src/caf\u00e9.txt")
    for bad in ("src/\u00a0a.txt", "src/a\u00a0.txt", "src/ a.txt",
                "src/<evil>.txt", "src/a|b.txt", "src/a?b.txt",
                "src/a*b.txt", 'src/a"b.txt', "src/con .txt",
                "src/con . .txt", "src/" + "\u00e9" * 200 + ".txt"):
        assert archive_relpath_or_none(bad) is None, bad
    assert archive_relpath_or_none("src/my file.txt") == "src/my file.txt"
    assert archive_relpath_or_none("src/caf\u00e9.txt") is not None
    with pytest.raises(PackageValidationError):
        _validate([("src/caf\u00e9.txt", "1"),
                   ("src/cafe\u0301.txt", "2")])


def test_roots_patterns_caps_judged():
    assert judged_archive_roots_or_none(
        ["src", "SRC", "src/", "caf\u00e9", "cafe\u0301"]) == \
        ("src", "caf\u00e9")
    assert judged_archive_roots_or_none([], allow_empty="false") is None
    assert judged_archive_roots_or_none([], allow_empty=1) is None
    assert judged_archive_roots_or_none([], allow_empty=True) == ()
    assert judged_archive_patterns_or_none(
        ["*.pem", "*.PEM", " *.pem "]) == ("*.pem",)
    assert judged_archive_cap_or_none(5, "x") is None
    assert judged_archive_cap_or_none(5, True) is None
    assert judged_archive_cap_or_none(10 ** 30, 10 ** 40) is None
    assert judged_archive_cap_or_none(5, 100) == 5


def test_marker_plain_bounded_no_secret():
    assert package_marker_or_none(b'{"version":"1.2.3"}') == \
        {"version": "1.2.3"}
    for raw in (
            b'{"version":"1.0","x":' + b"[" * 200 + b"]" * 200 + b"}",
            b'{"version":"1.0","x":"' + b"A" * 900000 + b'"}',
            json.dumps({"version": "1.0", "api_key": SECRET}).encode(),
            json.dumps({"version": "1.0", "note": SECRET}).encode(),
            b'{"Version":"9.9","version":"1.0"}',
            b'{"version":"1.0","version ":"2.0"}',
            b'{"version":"1.0","x":1e999}',
            b'{"version":"1.0","x":123456789012345678901234567890}',
    ):
        assert package_marker_or_none(raw) is None, raw[:60]


def test_zip_value_caps_and_label():
    assert exact_text_or_none("abc", "x") is None
    assert exact_text_or_none("abc", 10 ** 30) is None
    assert exact_text_or_none("abc", 10) == "abc"
    assert declared_size_or_none(5, "x") is None
    assert declared_size_or_none(5, 10 ** 30) is None
    assert declared_size_or_none(5, 100) == 5
    assert backup_label_or_none(SECRET) is None
    assert backup_label_or_none("a\u034fb") is None
    assert backup_label_or_none("a\u00a0b") is None
    assert backup_label_or_none("cafe\u0301") == "caf\u00e9"
    assert backup_label_or_none("my backup") == "my backup"


def test_validate_file_ancestor_conflict_and_is_under():
    with pytest.raises(PackageValidationError):
        _validate([("src/a.txt", "1"), ("src/a.txt/b.txt", "2")])
    with pytest.raises(PackageValidationError):
        _validate([("src/A.txt", "1"), ("src/a.txt/b.txt", "2")])
    assert _validate([("src/a/b.txt", "1"), ("src/a/c.txt", "2")])

    class EvilList(list):
        def __iter__(self):
            return iter(["src"])

    assert is_under("src/a.txt", EvilList(["evil"])) is False
    assert is_under("src/a.txt", "src") is True
    assert is_under("src/a.txt", [None]) is False
    assert is_under("../evil", ["src"]) is False


def test_extract_rel_info_match_and_no_duplicates(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    archive = _zip([("src/a.txt", "hello")])
    info = archive.infolist()[0]
    with pytest.raises(PackageValidationError):
        extract_zip_members(archive, [("src/evil.txt", info)], root)
    assert not (root / "src" / "evil.txt").exists()
    with pytest.raises(PackageValidationError):
        extract_zip_members(
            archive, [("src/a.txt", info), ("src/A.txt", info)], root)
    assert extract_zip_members(archive, [("src/a.txt", info)], root) == \
        ["src/a.txt"]


def test_marker_invalid_version_no_pyproject_fallback(tmp_path):
    (tmp_path / "JARVIS_RELEASE.json").write_text(
        json.dumps({"version": "not a version!!"}))
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nversion = "2.0.0"\n')
    with pytest.raises(PackageValidationError):
        read_package_version(tmp_path)
    (tmp_path / "JARVIS_RELEASE.json").write_text(
        json.dumps({"version": "1.2.3"}))
    assert read_package_version(tmp_path) == "1.2.3"
