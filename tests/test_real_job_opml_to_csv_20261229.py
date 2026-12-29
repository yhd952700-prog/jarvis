import csv, hashlib, json
from src.documents.opml_job import export_opml_csv

OPML = """<?xml version="1.0" encoding="UTF-8"?>
<opml version="2.0"><head><title>我的订阅</title></head><body>
<outline text="科技" title="科技">
  <outline text="示例博客" title="示例博客" type="rss"
           xmlUrl="https://example.com/feed.xml" htmlUrl="https://example.com/"/>
  <outline text="无标题源" type="rss" xmlUrl="https://api.example.com/rss"/>
</outline>
<outline text="重复" type="rss" xmlUrl="https://example.com/feed.xml"/>
</body></opml>"""


def test_opml_to_csv_and_manifest(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "a.opml").write_text(OPML, encoding="utf-8")
    (src / "bad.opml").write_text("<opml><body/></opml>", encoding="utf-8")
    (src / "note.txt").write_text("x", encoding="utf-8")
    out = tmp_path / "out" / "订阅.csv"
    m = export_opml_csv(src, out)
    assert m["converted"] == 1 and m["outlines"] == 2
    assert m["duplicates"] == 1
    assert m["failed"] == 1 and m["skipped"] == 1
    rows = list(csv.DictReader(out.read_text(encoding="utf-8").splitlines()))
    assert rows[0]["title"] == "示例博客"
    assert rows[0]["folder"] == "科技"
    assert rows[0]["xml_url"] == "https://example.com/feed.xml"
    assert rows[0]["html_url"] == "https://example.com/"
    assert rows[1]["title"] == "无标题源" and rows[1]["folder"] == "科技"
    assert rows[1]["source"] == "a.opml"
    assert hashlib.sha256(out.read_bytes()).hexdigest() == m["output_sha256"]
    assert json.loads((out.parent / "manifest.json").read_text(
        encoding="utf-8"))["outlines"] == 2


def test_rejects_output_in_source_and_wrong_suffix(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    for out in (src / "x.csv", tmp_path / "x.txt"):
        try:
            export_opml_csv(src, out); assert False
        except ValueError:
            pass
