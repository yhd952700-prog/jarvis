import hashlib, json, plistlib
from datetime import datetime, timezone
from src.documents.plist_job import convert_plist_folder


def test_plist_to_json_and_manifest(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    doc = {"名称": "贾维斯", "count": 3, "ratio": 1.5, "on": True,
           "when": datetime(2026, 12, 29, 9, 0, tzinfo=timezone.utc),
           "blob": b"\x00\x01\x02", "items": ["a", 2]}
    (src / "a.plist").write_bytes(plistlib.dumps(doc, fmt=plistlib.FMT_XML))
    (src / "b.plist").write_bytes(
        plistlib.dumps({"binary": True}, fmt=plistlib.FMT_BINARY))
    (src / "bad.plist").write_bytes(b"not a plist at all")
    (src / "note.txt").write_text("x", encoding="utf-8")
    out = tmp_path / "out"
    m = convert_plist_folder(src, out)
    assert m["converted"] == 2 and m["failed"] == 1 and m["skipped"] == 1
    a = json.loads((out / "a.json").read_text(encoding="utf-8"))
    assert a["名称"] == "贾维斯" and a["count"] == 3 and a["on"] is True
    assert a["when"] == {"$date": "2026-12-29T09:00:00"}
    assert a["blob"] == {"$data_base64": "AAEC"}
    assert a["items"] == ["a", 2]
    b = json.loads((out / "b.json").read_text(encoding="utf-8"))
    assert b == {"binary": True}
    entry = [e for e in m["files"] if e["source"] == "a.plist"][0]
    assert hashlib.sha256((out / "a.json").read_bytes()).hexdigest() \
        == entry["output_sha256"]
    assert json.loads((out / "manifest.json").read_text(
        encoding="utf-8"))["converted"] == 2
    assert not (out / "bad.json").exists()


def test_rejects_output_in_source(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    try:
        convert_plist_folder(src, src / "out"); assert False
    except ValueError:
        pass
