"""archive-check-d guards: encoded/split-secret second identities,
Windows device aliases, marker sensitive synonyms, marker-present
fallback, extract caps/dir members. Probe-proved 20261228."""
import io
import os
import zipfile

import pytest

from src.common.archive_value import (
    archive_relpath_or_none,
    judged_archive_patterns_or_none,
    judged_archive_roots_or_none,
    package_marker_or_none,
    package_version_or_none,
)
from src.common.zip_value import backup_label_or_none
from src.upgrade import archive as upgrade_archive
from src.upgrade.archive import extract_zip_members, read_package_version
from src.upgrade.errors import PackageValidationError

TOK = "A" * 24


def test_percent_encoded_second_identities_refuse():
    assert archive_relpath_or_none("%73rc/a.txt") is None
    assert archive_relpath_or_none("src/%2e%2e/evil.txt") is None
    assert archive_relpath_or_none("src/a%2fb.txt") is None
    assert judged_archive_roots_or_none(["src", "%73rc"]) is None
    assert judged_archive_patterns_or_none(["%73rc/**"]) is None
    assert backup_label_or_none("%61lice") is None
    assert package_marker_or_none(
        b'{"version":"1.0","vers%69on":"2.0"}') is None
    # Bare percent and legitimate names keep.
    assert archive_relpath_or_none("src/100%_done.txt") == \
        "src/100%_done.txt"
    assert archive_relpath_or_none("src/café/中文.txt") == \
        "src/café/中文.txt"


def test_split_secret_and_secret_version_refuse():
    assert archive_relpath_or_none(f"src/s.k-{TOK}.txt") is None
    assert judged_archive_patterns_or_none([f"src/s.k-{TOK}"]) is None
    assert package_marker_or_none(
        ('{"version":"1.0","note":"s.k-' + TOK + '"}').encode()) is None
    assert package_version_or_none(f"sk-{TOK}") is None
    assert package_version_or_none("1.") is None
    assert package_version_or_none("1..0") is None
    assert package_version_or_none("1.0-") is None
    assert package_version_or_none("1.2.3+build") == "1.2.3+build"
    assert package_version_or_none("2026.12.28") == "2026.12.28"


def test_windows_device_alias_and_shadow_segments_refuse():
    assert archive_relpath_or_none("src/CONIN$") is None
    assert archive_relpath_or_none("src/CONOUT$.txt") is None
    assert archive_relpath_or_none("src/CLOCK$") is None
    assert archive_relpath_or_none("src/\ue000a.txt") is None
    assert archive_relpath_or_none("src/\u0301a.txt") is None
    assert backup_label_or_none("\ue000abc") is None
    assert archive_relpath_or_none("src/console.txt") == "src/console.txt"


def test_marker_sensitive_synonyms_refuse():
    for key in ("jwt", "csrf", "signature", "pass_word", "pass-word",
                "session_id"):
        raw = ('{"version":"1.0","' + key + '":"x"}').encode()
        assert package_marker_or_none(raw) is None, key
    assert package_marker_or_none(
        b'{"version":"1.0","author":"alice"}') == \
        {"version": "1.0", "author": "alice"}


def test_marker_present_unreadable_never_falls_back(tmp_path):
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nversion = "9.9"\n', encoding="utf-8")
    # Absent marker: pyproject still works.
    assert read_package_version(tmp_path) == "9.9"
    os.symlink("/dev/null", tmp_path / "JARVIS_RELEASE.json")
    with pytest.raises(PackageValidationError):
        read_package_version(tmp_path)
    os.unlink(tmp_path / "JARVIS_RELEASE.json")
    (tmp_path / "JARVIS_RELEASE.json").mkdir()
    with pytest.raises(PackageValidationError):
        read_package_version(tmp_path)


def test_extract_dir_member_and_caps_refuse(tmp_path, monkeypatch):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("src/a.txt", "hello")
        zf.writestr("src/b.txt", "world")
        zf.writestr("src/dir/", "")
    buf.seek(0)
    with zipfile.ZipFile(buf) as zf:
        infos = {i.filename: i for i in zf.infolist()}
        with pytest.raises(PackageValidationError):
            extract_zip_members(
                zf, [("src/dir", infos["src/dir/"])], tmp_path)
        assert not (tmp_path / "src").exists()
        monkeypatch.setattr(upgrade_archive, "_EXTRACT_MAX_ENTRIES", 1)
        with pytest.raises(PackageValidationError):
            extract_zip_members(
                zf,
                [("src/a.txt", infos["src/a.txt"]),
                 ("src/b.txt", infos["src/b.txt"])],
                tmp_path)
        monkeypatch.setattr(upgrade_archive, "_EXTRACT_MAX_ENTRIES", 100)
        monkeypatch.setattr(upgrade_archive, "_EXTRACT_MAX_BYTES", 4)
        with pytest.raises(PackageValidationError):
            extract_zip_members(
                zf, [("src/a.txt", infos["src/a.txt"])], tmp_path)
        assert not (tmp_path / "src").exists()
        monkeypatch.setattr(upgrade_archive, "_EXTRACT_MAX_BYTES", 1024)
        assert extract_zip_members(
            zf, [("src/a.txt", infos["src/a.txt"])], tmp_path) == \
            ["src/a.txt"]
