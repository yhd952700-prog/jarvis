"""archive-check 20261227 guards: release archive judgement fail-closed."""
import io
import json
import zipfile

import pytest

from src.upgrade.archive import (
    extract_zip_members,
    read_package_version,
    safe_relpath,
    validate_release_zip,
)
from src.upgrade.errors import PackageValidationError

SECRET = "SECRETX-archive-probe"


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


def test_relpath_shapes_judged_neutral():
    for bad in (None, {"api_key": SECRET}, ["src/a"], "src/a\x00b",
                "src/a\nb", "src/" + "a" * 5000, f"../{SECRET}",
                "src/x.txt:evil", "src/CON", "src/nul.txt", "src/com1",
                "src/file.", "src/file /x", "/abs", "C:/x", "~/x"):
        with pytest.raises(PackageValidationError) as exc:
            safe_relpath(bad)
        assert SECRET not in str(exc.value)
    assert safe_relpath("src/./a.txt") == "src/a.txt"
    assert safe_relpath("src\\a.txt") == "src/a.txt"


def test_duplicate_and_case_duplicate_rejected():
    with pytest.raises(PackageValidationError):
        _validate([("src/a.txt", "1"), ("src/./a.txt", "2")])
    with pytest.raises(PackageValidationError):
        _validate([("src/A.txt", "1"), ("src/a.txt", "2")])


def test_roots_and_caps_judged():
    # bare string is one root, not per-char roots
    with pytest.raises(PackageValidationError):
        _validate([("s/evil.txt", "1")], install_roots="src")
    assert _validate([("src/a.txt", "1")], install_roots="src")
    for kw in ({"install_roots": []}, {"install_roots": [{"x": SECRET}]},
               {"protected_prefixes": [{"x": SECRET}]},
               {"max_uncompressed_bytes": float("nan")},
               {"max_uncompressed_bytes": True},
               {"max_uncompressed_bytes": -1},
               {"max_entries": 0}, {"max_entries": "5"}):
        with pytest.raises(PackageValidationError) as exc:
            _validate([("src/a.txt", "1")], **kw)
        assert SECRET not in str(exc.value)


def test_nonregular_and_dir_outside_rejected():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        zi = zipfile.ZipInfo("src/fifo")
        zi.external_attr = 0o010644 << 16
        z.writestr(zi, "x")
    buf.seek(0)
    with pytest.raises(PackageValidationError):
        validate_release_zip(zipfile.ZipFile(buf), install_roots=["src"],
                             protected_prefixes=[])
    with pytest.raises(PackageValidationError):
        _validate([("data/", ""), ("src/a.txt", "1")])


def test_extract_rejudges_and_refuses_symlink_parent(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    archive = _zip([("src/a.txt", "hello")])
    info = archive.infolist()[0]
    with pytest.raises(PackageValidationError):
        extract_zip_members(archive, [("../evil.txt", info)], root)
    assert not (tmp_path / "evil.txt").exists()
    outside = tmp_path / "outside"
    outside.mkdir()
    (root / "src").symlink_to(outside, target_is_directory=True)
    with pytest.raises(PackageValidationError):
        extract_zip_members(archive, [("src/a.txt", info)], root)
    assert not (outside / "a.txt").exists()


def test_extract_stream_bounded_by_declared_size(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    archive = _zip([("src/a.txt", "x" * 100)])
    info = archive.infolist()[0]
    info.file_size = 5  # declared smaller than stream
    with pytest.raises(PackageValidationError):
        extract_zip_members(archive, [("src/a.txt", info)], root)
    assert not (root / "src" / "a.txt").exists()


def test_package_version_judged(tmp_path):
    marker = tmp_path / "JARVIS_RELEASE.json"
    marker.write_text('{"version":"1.0","version":"9.9-evil"}')
    with pytest.raises(PackageValidationError):
        read_package_version(tmp_path)
    marker.write_text(json.dumps({"version": "1.0\n" + SECRET + "a" * 5000}))
    with pytest.raises(PackageValidationError) as exc:
        read_package_version(tmp_path)
    assert SECRET not in str(exc.value)
    with pytest.raises(PackageValidationError):
        read_package_version({"api_key": SECRET})
    marker.write_text(json.dumps({"version": "1.2.3"}))
    assert read_package_version(tmp_path) == "1.2.3"
