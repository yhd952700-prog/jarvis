"""checksum-check guards 20261227: garbage checksums never ride/crash."""
import base64
import hashlib

import pytest


def test_checksum_value_judgement():
    from src.common.checksum_value import (
        judged_content_md5, judged_etag, judged_md5_hex, judged_sha1_hex)
    assert judged_md5_hex("A" * 32) == "a" * 32
    assert judged_sha1_hex("B" * 40) == "b" * 40
    for bad in ("", None, ["a"], True, 123, "g" * 32, "a" * 31):
        assert judged_md5_hex(bad) is None
        assert judged_sha1_hex(bad) is None
    raw = hashlib.md5(b"x", usedforsecurity=False).digest()
    b64 = base64.b64encode(raw).decode()
    assert judged_content_md5(b64) == b64
    assert judged_content_md5(raw.hex().upper()) == b64
    for bad in ("not-base64!!", ["x"], "a\r\nInjected: 1", "AAAA"):
        assert judged_content_md5(bad) is None
    assert judged_etag('"abc"') == '"abc"'
    assert judged_etag('W/"abc"') == 'W/"abc"'
    assert judged_etag("12345") == "12345"
    for bad in ("", None, ["x"], "a\r\nInjected: 1", "a b", '"unclosed'):
        assert judged_etag(bad) is None


def test_medium_uploaded_image_judged():
    from src.integrations.medium_adapter import MediumUploadedImage
    img = MediumUploadedImage(url={"s": "secret"}, md5=["x"])
    assert img.url == "" and img.md5 == ""
    img = MediumUploadedImage(url="https://x/y.png", md5="A" * 32)
    assert img.md5 == "a" * 32
    assert MediumUploadedImage(url="https://x", md5="garbage!!").md5 == ""


def test_box_sha1_etag_content_md5_judged():
    pytest.importorskip("requests_toolbelt")
    from src.integrations.box_adapter import BoxFile, BoxFolder
    f = BoxFile(sha1="zz secret", etag="a\r\nInjected: 1")
    assert f.sha1 == "" and f.etag == ""
    assert BoxFile(sha1="B" * 40, etag='"v1"').sha1 == "b" * 40
    assert BoxFolder(etag=["x"]).etag == ""


def test_cli_backup_record_checksum_judged():
    from src.cli.backup_commands import CliBackupRecord, CliBackupType
    rec = CliBackupRecord("b1", CliBackupType.FULL, [], checksum="A" * 64)
    assert rec.checksum == "a" * 64
    assert CliBackupRecord("b1", CliBackupType.FULL, []).checksum == ""
    with pytest.raises(ValueError):
        CliBackupRecord("b1", CliBackupType.FULL, [], checksum="garbage!!")


def test_if_none_match_garbage_no_crash():
    from src.gateway.console_static import _if_none_match_matches
    assert _if_none_match_matches('"abc"', '"abc"')
    assert _if_none_match_matches('W/"abc"', '"abc"')
    assert not _if_none_match_matches(["x"], '"abc"')
    assert not _if_none_match_matches('"abc"', ["x"])
    assert not _if_none_match_matches(None, None)


def test_member_checksums_garbage_rejected():
    from src.gateway.be_suggest_c import member_checksums
    good = member_checksums({"a": bytearray(b"x")})
    assert good == {"a": hashlib.sha256(b"x").hexdigest()}
    for bad in ({"a": "text"}, {("a",): b"x"}, {"": b"x"},
                {"a": {"secret": 1}}, [("a", b"x")], None):
        with pytest.raises((TypeError, ValueError)):
            member_checksums(bad)
