import csv, hashlib, json
from src.documents.har_job import export_har_csv

HAR = json.dumps({"log": {"version": "1.2", "entries": [
    {"startedDateTime": "2026-12-29T10:00:00Z", "time": 123.4,
     "request": {"method": "GET",
                 "url": "https://example.com/路径?token=SECRET",
                 "headers": [{"name": "Cookie", "value": "s=SECRET"}]},
     "response": {"status": 200, "statusText": "OK",
                  "content": {"mimeType": "text/html", "size": 2048}}},
    {"startedDateTime": "2026-12-29T10:00:01Z", "time": 50,
     "request": {"method": "POST", "url": "https://api.example.com/v1/x",
                 "postData": {"text": "password=SECRET"}},
     "response": {"status": 404, "statusText": "Not Found",
                  "content": {"mimeType": "application/json", "size": 12}}},
]}}, ensure_ascii=False)


def test_har_to_csv_and_manifest(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "a.har").write_text(HAR, encoding="utf-8")
    (src / "bad.har").write_text('{"log":{}}', encoding="utf-8")
    (src / "note.txt").write_text("x", encoding="utf-8")
    out = tmp_path / "out" / "抓包.csv"
    m = export_har_csv(src, out)
    assert m["converted"] == 1 and m["entries_count"] == 2
    assert m["failed"] == 1 and m["skipped"] == 1
    text = out.read_text(encoding="utf-8")
    assert "SECRET" not in text
    rows = list(csv.DictReader(text.splitlines()))
    assert rows[0]["method"] == "GET" and rows[0]["status"] == "200"
    assert rows[0]["url"] == "https://example.com/路径"
    assert rows[0]["mime_type"] == "text/html"
    assert rows[0]["response_bytes"] == "2048"
    assert rows[0]["time_ms"] == "123.4"
    assert rows[1]["method"] == "POST" and rows[1]["status"] == "404"
    assert rows[1]["source"] == "a.har"
    assert hashlib.sha256(out.read_bytes()).hexdigest() == m["output_sha256"]
    assert json.loads((out.parent / "manifest.json").read_text(
        encoding="utf-8"))["entries_count"] == 2


def test_rejects_output_in_source_and_wrong_suffix(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    for out in (src / "x.csv", tmp_path / "x.txt"):
        try:
            export_har_csv(src, out); assert False
        except ValueError:
            pass
