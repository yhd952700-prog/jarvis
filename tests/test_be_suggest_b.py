import io, zipfile, time
import pytest
from src.security.upload_scan import scan_bytes, EICAR
from src.audit.export import export_jsonl, retention_due
from src.plugins.version_registry import VersionRegistry
from src.common.provenance import attach, Provenance

def _zip(members):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for n, d in members.items():
            z.writestr(n, d)
    return buf.getvalue()

def test_scan_clean_and_eicar():
    assert scan_bytes(b"hello").ok
    assert not scan_bytes(EICAR).ok

def test_scan_macro_and_traversal():
    assert "office_macro_present" in scan_bytes(_zip({"word/vbaProject.bin": b"x"})).findings
    assert "archive_path_traversal" in scan_bytes(_zip({"../evil": b"x"})).findings

def test_audit_export_redacts_and_hold():
    out = export_jsonl([{"event_id": "1", "api_key": "sekret", "x": 1}], ["1"])
    assert "sekret" not in out and '"legal_hold": true' in out
    assert retention_due(time.time() - 400 * 86400, 180)
    assert not retention_due(time.time() - 400 * 86400, 180, legal_hold=True)

def test_version_registry_rollback():
    r = VersionRegistry()
    r.register("skill", "1.0.0", "a", score=0.8)
    r.register("skill", "1.1.0", "b", score=0.7)
    assert r.active("skill").version == "1.1.0"
    r.rollback("skill", "1.0.0")
    assert r.active("skill").version == "1.0.0"
    with pytest.raises(ValueError):
        r.register("skill", "bad!!", "c")

def test_provenance():
    out = attach({"answer": 1}, source="tool:x", uncertainty=0.2)
    assert out["provenance"]["source"] == "tool:x"
    with pytest.raises(Exception):
        Provenance(source="", uncertainty=0.1)
