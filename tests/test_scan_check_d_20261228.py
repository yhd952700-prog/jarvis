"""scan-check-d guards: evasion views, bounded scans, member identity,
unscannable archives. Probe-proven 2026-12-28, temp dirs only."""
import bz2
import io
import lzma
import zipfile

from src.common.leak_scan import log_member_name, scan_text
from src.common.scan_value import (
    bad_member_name, benign_value, hits_clean, omitted_clean,
    payload_topics, repo_urls_clean,
)

S = "sk-" + "A" * 20


def test_evasion_views_hit():
    for text in (
        "p\u0430ssword=hunter2secret99",          # Cyrillic а
        "password&#61;hunter2secret99",            # entity =
        "passwo\u0301rd=hunter2secret99",          # combining mark
        "pass\u202eword=hunter2secret99",          # bidi control
        r'{"pass\u0077ord": "hunter2secret99"}',  # unicode escape
        "s,k-" + "A" * 20,                          # split prefix
        "&#115;k-" + "A" * 20,                      # entity s
    ):
        assert scan_text(text), text
    # benign prose / placeholders stay clean
    assert scan_text("key=configured token=present") == {}
    assert scan_text("100% coverage, fish & chips") == {}
    assert scan_text("password=***REDACTED***") == {}


def test_placeholder_secret_tail_not_benign():
    assert benign_value("<your-api-key>", set())
    assert benign_value("<your-api-key-here>", set())
    assert not benign_value(f"<api-key {S}>", set())
    assert not benign_value(f"<your {S}>", set())


def test_bounded_scans_collect_real_rows():
    garbage = {f"g{i}": 0 for i in range(1000)}
    assert hits_clean({**garbage, "real": 5}) == {"real": 5}
    assert hits_clean({"a": 1, "\uff41": 2, "A": 3}) == {"a": 6}
    rows = [{"name": "x", "hits": {}, "total": 0}] * 10000
    rows.append({"name": "real.log", "hits": {"k": 2}, "total": 2})
    cleaned = omitted_clean(rows)
    assert cleaned[-1]["name"] == "real.log"
    # total never below its own hits sum; same name merges
    merged = omitted_clean([
        {"name": "a.log", "hits": {"k": 5}, "total": 1},
        {"name": "a.log", "hits": {"k": 2}, "total": 2},
    ])
    assert merged == [{"name": "a.log", "hits": {"k": 7}, "total": 7}]
    assert repo_urls_clean([123] * 1000 + ["https://example.com/r"]) == [
        "invalid", "https://example.com/r"]
    assert payload_topics([123] * 50 + ["real"]) == ["real"]


def test_repo_url_schemes():
    assert repo_urls_clean(["javascript:alert(1)"]) == ["invalid"]
    assert repo_urls_clean(["data:text/html;base64,AAAA"]) == ["invalid"]
    assert repo_urls_clean(["https://example.com/r"]) == [
        "https://example.com/r"]


def test_member_identity_shapes():
    for name in ("%2e%2e/evil", "..;/evil", "a.txt:stream", "CON",
                 "a/CON.txt", "a/file.", "a/file ", "&#46;&#46;/evil",
                 "a/%2e%2e/b", "a/nul.log"):
        assert bad_member_name(name), name
    for name in ("normal.txt", "a/my file.txt", ".hidden", "a/..hidden/b",
                 "100%_done.txt", "café.txt"):
        assert not bad_member_name(name), name
    assert log_member_name("error.log:ads") == "issue.log"
    assert log_member_name("error\uff0elog") == "issue.log"


def _zip(members):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, data in members:
            z.writestr(name, data)
    return buf.getvalue()


def test_unscannable_and_compressed_archives(monkeypatch):
    from src.security import upload_scan as u
    facts = []

    def fake(params, finding_count=None):
        facts.append(dict(params))
        if params["phase"] == "preliminary":
            return {"findings": [], "run_clamav": False}
        return {"append": None, "ok": True, "scanner": "x"}

    monkeypatch.setattr(u, "_judge", fake)
    inner = _zip([("../evil", b"x"), ("vbaProject.bin", b"M")])
    for data, fn in ((bz2.compress(inner), "a.bz2"),
                     (lzma.compress(inner), "a.xz")):
        facts.clear()
        u.scan_bytes(data, fn)
        assert facts[0]["any_bad_member"] and facts[0]["any_macro"], fn
    for data, fn in ((b"7z\xbc\xaf\x27\x1c" + b"\x00" * 50, "a.7z"),
                     (b"Rar!\x1a\x07\x01\x00" + b"\x00" * 50, "a.rar")):
        facts.clear()
        u.scan_bytes(data, fn)
        assert facts[0]["archive_corrupt"], fn
    facts.clear()
    u.scan_bytes(_zip([("word/vbaProject.bin ", b"M")]), "a.docx")
    assert facts[0]["any_macro"]
    facts.clear()
    u.scan_bytes(b"hello", "a.xlsm ")
    assert facts[0]["any_macro"]
