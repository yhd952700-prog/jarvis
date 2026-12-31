"""scan-check-b guards: docs/SCAN-CHECK-B-20261227.md"""
import gzip, io, zipfile
import pytest
from src.common import leak_scan as L
from src.common.scan_value import (
    benign_value, count_or_zero, hits_clean, omitted_clean,
    repo_urls_clean, single_line,
)

def test_fake_empty_and_evil_shapes_fail_closed():
    class EvilEq:
        def __eq__(self, o): return True
        __hash__ = object.__hash__
    assert L.scan_text(EvilEq()) == {"不可扫描": 1}
    class EvilStr(str):
        def strip(self, *a): raise RuntimeError("SECRET123")
    assert benign_value(EvilStr("configured"), L.BENIGN_VALUES) is False
    assert single_line(EvilStr("a\nb")) == ""
    class EvilDict(dict):
        def items(self): raise RuntimeError("SECRET123")
    assert hits_clean(EvilDict(a=1)) == {}
    assert omitted_clean([EvilDict(name="x")]) == []
    class EvilList(list):
        def __iter__(self): raise RuntimeError("SECRET123")
    assert omitted_clean(EvilList()) == []
    class EvilInt(int):
        def __lt__(self, o): raise RuntimeError("SECRET123")
    assert count_or_zero(EvilInt(5)) == 0
    assert "SECRET123456" not in str(repo_urls_clean([{"api_key": "SECRET123456"}]))
    assert repo_urls_clean([123, None]) == ["invalid"]  # deduped (intel-check-c)

def test_credential_fields_and_evasion_views():
    for s in ("pas" "sword=hunter2sec" "ret99", '"pas' 'sword": "hunter2sec' 'ret99"',
              "cli" "ent_sec" "ret" "=abcdefgh12345678", "acc" "ess_tok" "en=abcdefgh12345678",
              "ref" "resh_tok" "en" ": abcdefgh12345678", "sec" "ret=abcdefgh12345678",
              "tok" "en" "=abcdefgh12345678",
              "Authorization: ApiKey abcdefgh12345678",
              "sk-\u200babcdefgh1234", "key\uff1dabcdefgh1234"):
        assert L.scan_text(s), s.split("=")[0]
    for s in ("password=configured", "token=none", "secret=redacted",
              "password=***REDACTED***", "access_token=<redacted>",
              "token_count=12345678"):
        assert L.scan_text(s) == {}, s

def _facts(monkeypatch):
    from src.security import upload_scan as U
    facts = []
    def fake(p, finding_count=None):
        facts.append(p)
        return ({"findings": [], "run_clamav": False}
                if p["phase"] == "preliminary"
                else {"append": None, "ok": True, "scanner": "x"})
    monkeypatch.setattr(U, "_judge", fake)
    return U, facts

def test_nested_archive_symlink_gzip_facts(monkeypatch):
    U, facts = _facts(monkeypatch)
    inner = io.BytesIO()
    with zipfile.ZipFile(inner, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("../evil.exe", "x")
        z.writestr("word/vbaProject.bin", "x")
        z.writestr("e.txt", U.EICAR)
    outer = io.BytesIO()
    with zipfile.ZipFile(outer, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("inner.zip", inner.getvalue())
    U.scan_bytes(outer.getvalue())
    f = facts[0]
    assert f["any_bad_member"] is True and f["any_macro"] is True
    assert f["eicar"] is True and f["entry_count"] >= 4
    facts.clear()
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        info = zipfile.ZipInfo("link")
        info.external_attr = 0o120777 << 16
        z.writestr(info, "/etc/passwd")
    U.scan_bytes(buf.getvalue())
    assert facts[0]["any_bad_member"] is True
    facts.clear()
    U.scan_bytes(gzip.compress(U.EICAR))
    assert facts[0]["eicar"] is True
    facts.clear()
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("[Content_Types].xml", "x")
    U.scan_bytes(buf.getvalue(), "evil.xlsm")
    assert facts[0]["any_macro"] is True
    facts.clear()
    U.scan_bytes(buf.getvalue(), {"name": "SECRET123"})
    assert facts[0]["any_macro"] is False  # container filename never trusted/crashes

def test_intel_budget_subclass_rejected():
    from src.intel.models import ScanBudget
    from src.intel.scanner import IntelScanner
    class FakeBudget(ScanBudget):
        def reserve_repo(self): return True
    class Store:
        def get_candidate(self, u): return None
        def __getattr__(self, k): return lambda *a, **kw: None
    class Client:
        budget = None
    s = IntelScanner(Store(), Client())
    with pytest.raises(ValueError):
        s.scan([], budget=FakeBudget(), write_report_file=False)
