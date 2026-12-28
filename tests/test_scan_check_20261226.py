"""scan-check guards: docs/SCAN-CHECK-20261226.md"""
import io, tarfile, zipfile
import pytest
from src.common import leak_scan as L
from src.common.scan_value import hits_clean, omitted_clean

def test_benign_placeholder_bypass_closed():
    assert L.scan_text("key=***realSecret12345")
    assert L.scan_text("key=<realSecret12345>")
    assert L.scan_text("api_key=***abcdef123456")
    assert L.scan_text("key=***REDACTED***")=={}
    assert L.scan_text("key=configured")=={}
    assert L.scan_text("key=<redacted>")=={}
    assert L.scan_text("-----begin " + "private key-----")
    assert L.scan_text("Bearer ***abcdef12345678")
    assert L.scan_text("Bearer ***REDACTED***")=={}

def test_scan_text_shapes_fail_closed():
    assert L.scan_text(b"sk-abcdefgh1234")
    assert L.scan_text(bytearray(b"sk-abcdefgh1234"))
    assert L.scan_text(None)=={}
    assert L.scan_text(["sk-abcdefgh1234"])  # unscannable counts as hit
    assert L.total_hits({"x":-5,"y":2,"z":"3","w":True})==2
    assert "\n" not in L.format_hits({"a\nFAKE=9":1})
    assert hits_clean("nope")=={} and omitted_clean("abc")==[]

def test_omitted_shapes_no_injection_no_crash():
    items=[{"name":"a\n- fake","total":"x","hits":{"r":"y","s":2}}, "junk", {"name":"b","total":-3}]
    rep=L.scan_rule_hit_report(items)
    assert rep["total_omitted"]==2 and rep["hits"][0]["total"]==2
    assert "\n- fake" not in L.omitted_members_text(items)
    assert L.omitted_note("abc")
    assert L.log_member_name(None)=="unnamed.log"
    assert L.log_member_name("../../etc/error.log")=="issue.log"
    assert "包含 0 个" in L.completeness_line(-1,"x")

def test_upload_scan_facts(monkeypatch):
    from src.security import upload_scan as U
    facts=[]
    def fake(p, finding_count=None):
        facts.append(p)
        return {"findings":[],"run_clamav":True} if p["phase"]=="preliminary" else {"append":None,"ok":True,"scanner":"builtin-archive"}
    monkeypatch.setattr(U,"_judge",fake)
    buf=io.BytesIO()
    with tarfile.open(fileobj=buf,mode="w") as t:
        data=b"\0"*100000; info=tarfile.TarInfo("big.bin"); info.size=len(data)
        t.addfile(info,io.BytesIO(data))
    U.scan_bytes(buf.getvalue())
    assert facts[0]["total_uncompressed"]==100000
    facts.clear(); buf=io.BytesIO()
    with zipfile.ZipFile(buf,"w") as z: z.writestr("C:\\evil.exe","x")
    U.scan_bytes(buf.getvalue()); assert facts[0]["any_bad_member"] is True
    with pytest.raises(ValueError): U.scan_bytes("hello")
    with pytest.raises(ValueError): U.scan_bytes(None)
    assert U.scan_bytes(b"\x1f\x8b"+b"x"*100).ok is True  # corrupt fact, judge decides

def test_intel_scan_inputs():
    from src.intel.scanner import IntelScanner
    class Store:
        def get_candidate(self,u): return None
        def __getattr__(self,k): return lambda *a,**kw: None
    class Rec:
        fetched=False; reason="x"; attempted_at="t"; url="u"; payload=None
        def to_dict(self): return {}
    class Client:
        budget=None
        def get_repo(self,o,n): return Rec()
    s=IntelScanner(Store(),Client())
    r=s.scan("owner/repo",write_report_file=False)
    assert len(r.candidates)==1
    r=s.scan(["bad url","bad url"],write_report_file="false")
    assert len(r.candidates)==1 and r.report_path is None
    with pytest.raises(ValueError): s.scan([],category=["x"],write_report_file=False)
    with pytest.raises(ValueError): s.scan([],budget=False,write_report_file=False)
    r=s.scan([123,None],write_report_file=False)
    assert len(r.candidates)==1  # invalid deduped (intel-check-c)
