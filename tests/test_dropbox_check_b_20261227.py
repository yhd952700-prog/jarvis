"""dropbox-check-b 20261227 守卫：网盘残留面。"""
import os
from unittest.mock import patch

import pytest

import src.integrations.dropbox_adapter as da
from src.common.dropbox_value import (
    dbx_path_or_raise, dbx_settings_or_raise, dbx_url_or_raise,
)
from src.integrations.base_adapter import IntegrationConfig
from src.integrations.dropbox_adapter import (
    DropboxAdapter, DropboxFileMetadata, DropboxSearchResult,
    DropboxWriteMode,
)

SECRET = "sk-" + "A" * 40


class _Gate:
    def require(self, *a, **k):
        pass


def _adapter(base="https://api.dropboxapi.com/2"):
    ad = DropboxAdapter(IntegrationConfig(
        name="dropbox", base_url=base, access_token="tok123"))
    ad.set_central_approval_gate(_Gate())
    return ad


class _Resp:
    status = 200
    headers = {}

    def __init__(self, body=b'{"id":"id:1","name":"f"}'):
        self._body = body

    def read(self, n=-1):
        return self._body if n < 0 else self._body[:n]

    def __enter__(self):
        return self

    def __exit__(self, *a):
        pass


def test_official_hosts_pinned_and_update_union():
    with pytest.raises(Exception):
        _adapter("https://evil.example/2")
    ad = _adapter()
    ad._content_url = "https://evil.example/2"
    ad.config.base_url = "https://evil.example/2"
    seen = {}

    def fake(req, timeout=None):
        seen["url"] = req.full_url
        seen["arg"] = req.headers.get("Dropbox-api-arg")
        return _Resp()

    with patch.object(da, "credential_safe_urlopen", fake):
        with pytest.raises(Exception):
            ad.upload_file("/f.txt", b"hi",
                           mode=DropboxWriteMode.UPDATE)
        ad.upload_file("/f.txt", b"hi",
                       mode=DropboxWriteMode.UPDATE, rev="rev1")
    assert seen["url"].startswith(
        "https://content.dropboxapi.com/2/")
    assert '"update": "rev1"' in seen["arg"]
    assert '".tag": "update"' in seen["arg"]
    # tampered api base refused before any call
    with pytest.raises(Exception):
        ad._api_call("users/get_current_account")
    # tampered token shape refused, never in header
    ad2 = _adapter()
    ad2.config.access_token = ["tok"]
    with patch.object(da, "credential_safe_urlopen", fake):
        with pytest.raises(Exception):
            ad2.upload_file("/f.txt", b"hi")


def test_local_symlink_and_bounded(tmp_path):
    target = tmp_path / "target.txt"
    target.write_text("TARGET")
    link = tmp_path / "link.txt"
    os.symlink(target, link)
    ad = _adapter()
    ad.upload_file = lambda p, data, **k: DropboxFileMetadata(
        id="id:1")
    with pytest.raises(Exception):
        ad.upload_file_from_path(str(link), "/f.txt")
    ad.download_file = lambda p, **k: b"PWNED"
    ad.get_metadata = lambda p: DropboxFileMetadata(id="id:1")
    with pytest.raises(Exception):
        ad.download_file_to_path("/f.txt", str(link))
    assert target.read_text() == "TARGET"
    # normal local round trip still works
    src = tmp_path / "src.txt"
    src.write_bytes(b"hello")
    got = {}
    ad.upload_file = lambda p, data, **k: got.update(
        data=data) or DropboxFileMetadata(id="id:1")
    ad.upload_file_from_path(str(src), "/f.txt")
    assert got["data"] == b"hello"
    out = tmp_path / "out.txt"
    ad.download_file_to_path("/f.txt", str(out))
    assert out.read_bytes() == b"PWNED"


def test_response_strict_and_bounded():
    ad = _adapter()
    dup = _Resp(b'{"account_id":"dbid:good",'
                b'"account_id":"dbid:evil","x":NaN}')
    with patch.object(da, "credential_safe_urlopen",
                      lambda req, timeout=None: dup):
        with pytest.raises(Exception):
            ad._api_call("users/get_current_account")
    big = _Resp(b"x" * (11 * 1024 * 1024))
    with patch.object(da, "credential_safe_urlopen",
                      lambda req, timeout=None: big):
        with pytest.raises(Exception):
            ad._api_call("users/get_current_account")
    # download meta duplicate keys: content returned, no evil cache
    resp = _Resp(b"data")
    resp.headers = {"Dropbox-API-Result":
                    '{"id":"id:good","id":"id:evil","name":"f"}'}
    with patch.object(da, "credential_safe_urlopen",
                      lambda req, timeout=None: resp):
        assert ad.download_file("/f.txt") == b"data"
    assert not ad._cached_metadata


def test_exact_shapes_and_status():
    sr = DropboxSearchResult(
        metadata=DropboxFileMetadata(id="id:1"),
        highlights=[{"highlight": SECRET, "api_key": SECRET}])
    assert SECRET not in str(sr.highlights)

    class EvilStr(str):
        def encode(self, *a, **k):
            return SECRET.encode()

    ad = _adapter()
    with pytest.raises(Exception):
        ad.create_paper_doc("t", EvilStr("hello"))
    ad._cached_metadata = "banana"
    ad._user_name = SECRET
    status = ad.get_status()
    assert status.extra["cached_metadata"] == 0
    assert SECRET not in str(status.extra)
    with pytest.raises(ValueError):
        dbx_url_or_raise("http://127.0.0.1/admin")
    assert dbx_url_or_raise(
        "https://www.dropbox.com/s/abc/f.txt")
    for bad in ("/a\\b", "/%2e%2e/etc", "/a/%2f/b"):
        with pytest.raises(ValueError):
            dbx_path_or_raise(bad)
    for bad in ("2000-01-01T00:00:00Z", "2999-01-01"):
        with pytest.raises(ValueError):
            dbx_settings_or_raise({"expires": bad})
    assert dbx_settings_or_raise(
        {"expires": "2999-01-01T00:00:00Z"})
