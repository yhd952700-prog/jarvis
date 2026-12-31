"""archive-check-e guards: encrypted/unsupported members, marker
synonyms, entity/wrapped identities, canonical version."""
import io
import json
import zipfile

import pytest

from src.common.archive_value import (
    archive_relpath_or_none,
    judged_archive_patterns_or_none,
    package_marker_or_none,
    package_version_or_none,
)
from src.upgrade.archive import extract_zip_members, validate_release_zip
from src.upgrade.errors import PackageValidationError


def _zip(mods=None, name="src/a.txt", data="hello"):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(name, data)
    buf.seek(0)
    archive = zipfile.ZipFile(buf)
    for key, value in (mods or {}).items():
        setattr(archive.infolist()[0], key, value)
    return archive


def test_encrypted_and_unsupported_members_refuse_at_validate(tmp_path):
    for mods in ({"flag_bits": 1}, {"compress_type": 99},
                 {"external_attr": 2 ** 70}):
        archive = _zip(mods)
        with pytest.raises(PackageValidationError):
            validate_release_zip(archive, install_roots=["src"],
                                 protected_prefixes=[])
        members = [("src/a.txt", archive.infolist()[0])]
        with pytest.raises(PackageValidationError):
            extract_zip_members(archive, members, tmp_path)
    # Stored/deflate real members still pass end to end.
    archive = _zip()
    members = validate_release_zip(archive, install_roots=["src"],
                                   protected_prefixes=[])
    assert extract_zip_members(archive, members, tmp_path) == ["src/a.txt"]


def test_directory_member_with_payload_refuses():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("src/", "x" * 10)
        z.writestr("src/a.txt", "hi")
    buf.seek(0)
    with pytest.raises(PackageValidationError):
        validate_release_zip(zipfile.ZipFile(buf), install_roots=["src"],
                             protected_prefixes=[])


def test_marker_sensitive_synonyms_refuse():
    for key in ("authorization", "privatekey", "accesskey", "secretkey",
                "clientsecret", "mnemonic", "seedphrase", "dsn",
                "passwords", "tokens", "secrets", "passwd2"):
        raw = json.dumps({key: "1.0"}).encode()
        assert package_marker_or_none(raw) is None, key
    assert package_marker_or_none(b'{"version":"1.2.3","author":"x"}') \
        == {"version": "1.2.3", "author": "x"}


def test_entity_and_wrapped_identities_refuse():
    assert archive_relpath_or_none("&#115;rc/a.txt") is None
    assert archive_relpath_or_none("src/&#97;.txt") is None
    assert judged_archive_patterns_or_none(["&#115;rc/**"]) is None
    for key in ("vers&#105;on", "(version)", "version,", ".version"):
        raw = json.dumps({key: "1.0"}).encode()
        assert package_marker_or_none(raw) is None, key
    # Entity shadow beside the exact key is a second identity.
    raw = b'{"version":"1","vers&#105;on":"2"}'
    assert package_marker_or_none(raw) is None
    assert archive_relpath_or_none("src/café.txt") == "src/café.txt"
    assert archive_relpath_or_none("src/100%_done.txt") \
        == "src/100%_done.txt"


def test_version_canonical_numeric_segments():
    assert package_version_or_none("01.2.3") is None
    assert package_version_or_none("1.02") is None
    assert package_version_or_none("999999999999999999999.0") is None
    assert package_version_or_none("1.2.3+build") == "1.2.3+build"
    assert package_version_or_none("2026.12.28") == "2026.12.28"
    assert package_version_or_none("1.0") == "1.0"
