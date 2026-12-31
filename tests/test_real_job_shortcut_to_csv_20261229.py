import csv, hashlib, json, plistlib
from src.documents.shortcut_job import export_shortcut_csv

def test_shortcut_to_csv_and_manifest(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "a.url").write_text(
        "[InternetShortcut]\nURL=https://user:secret@example.com/path/page?token=abc123#frag\n",
        encoding="utf-8")
    (src / "b.webloc").write_bytes(plistlib.dumps(
        {"URL": "https://中文.example/资料?key=xyz"}))
    (src / "bad.url").write_text("not ini at all", encoding="utf-8")
    (src / "note.txt").write_text("x", encoding="utf-8")
    out = tmp_path / "out" / "快捷方式清单.csv"
    m = export_shortcut_csv(src, out)
    assert m["converted"] == 2 and m["shortcuts"] == 2
    assert m["failed"] == 1 and m["skipped"] == 1
    text = out.read_text(encoding="utf-8")
    for secret in ("secret", "token", "abc123", "key=xyz", "frag"):
        assert secret not in text
    rows = list(csv.DictReader(text.splitlines()))
    assert rows[0]["source"] == "a.url" and rows[0]["scheme"] == "https"
    assert rows[0]["host"] == "example.com" and rows[0]["path"] == "/path/page"
    assert rows[1]["source"] == "b.webloc" and rows[1]["path"] == "/资料"
    assert hashlib.sha256(out.read_bytes()).hexdigest() == m["output_sha256"]
    assert json.loads((out.parent / "manifest.json").read_text(
        encoding="utf-8"))["shortcuts"] == 2

def test_rejects_output_in_source_and_wrong_suffix(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    for out in (src / "x.csv", tmp_path / "x.txt"):
        try:
            export_shortcut_csv(src, out); assert False
        except ValueError:
            pass
