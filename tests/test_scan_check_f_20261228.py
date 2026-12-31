"""scan-check-f guards: encoded/device member identity, URL schemes,
unscannable archive magic, nested macro members. Temp dirs only."""
import bz2
import io
import lzma
import zipfile

from src.common.leak_scan import log_member_name
from src.common.scan_value import bad_member_name, repo_urls_clean


def test_member_encoded_device_bidi():
    for name in ("%2e%2e%2fevil", "%252e%252e%252fevil", "a/%2e%2e%5cb",
                 "a/COM1", "a/LPT9.txt", "a/aux", "a/prn.txt", "CON ",
                 "a/con .txt", "a/file\u202e.txt", "a/%c0%ae%c0%ae/b",
                 "a/..;/b"):
        assert bad_member_name(name), name
    for name in ("a/com10.txt", "a/console.txt", "a/auxiliary.txt",
                 "100%_done.txt", "café.txt"):
        assert not bad_member_name(name), name
    assert log_member_name("error\u2024log") == "issue.log"
    assert log_member_name("error.log:ads") == "issue.log"


def test_repo_url_scheme_allowlist():
    for url in ("ftp://example.com/r", "file:///etc/passwd",
                "//example.com/r", "JaVaScRiPt:alert(1)",
                "jav&#x09;ascript:alert(1)"):
        assert repo_urls_clean([url]) == ["invalid"], url
    assert repo_urls_clean(["https://example.com/r"]) == [
        "https://example.com/r"]


def _zip(members):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, data in members:
            z.writestr(name, data)
    return buf.getvalue()


def test_unscannable_magic_and_nested_macro(monkeypatch):
    from src.security import upload_scan as u
    facts = []

    def fake(params, finding_count=None):
        facts.append(dict(params))
        if params["phase"] == "preliminary":
            return {"findings": [], "run_clamav": False}
        return {"append": None, "ok": True, "scanner": "x"}

    monkeypatch.setattr(u, "_judge", fake)
    for data, fn in ((b"PK\x03\x04" + b"\x00" * 50, "a.zip"),
                     (bz2.compress(b"hello"), "a.bz2"),
                     (lzma.compress(b"hello"), "a.xz")):
        facts.clear()
        u.scan_bytes(data, fn)
        if fn == "a.zip":
            assert facts[0]["archive_corrupt"], fn
        else:  # plain compressed text is scanned, not corrupt/none
            assert not facts[0]["archive_corrupt"], fn
            assert facts[0]["archive_kind"] != "none", fn
    facts.clear()
    u.scan_bytes(_zip([("inner.xlsm", b"hello")]), "a.zip")
    assert facts[0]["any_macro"]
