import csv, hashlib, json
from src.documents.feeds_job import export_feeds_csv

RSS = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel><title>例子频道</title><link>https://example.com/</link>
<item><title>文章甲</title><link>https://example.com/a</link><guid>id-a</guid>
<pubDate>Mon, 29 Dec 2026 10:00:00 GMT</pubDate><description>摘要甲</description></item>
<item><title>文章乙</title><link>https://example.com/b</link><guid>id-b</guid>
<pubDate>Mon, 29 Dec 2026 11:00:00 GMT</pubDate><description>摘要乙</description></item>
</channel></rss>
"""
ATOM = """<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom"><title>原子频道</title>
<entry><title>文章甲副本</title><link href="https://example.com/a"/><id>id-a</id>
<updated>2026-12-29T12:00:00Z</updated><summary>副本摘要</summary></entry>
<entry><title>文章丙</title><link href="https://example.com/c"/><id>id-c</id>
<updated>2026-12-29T13:00:00Z</updated><summary>摘要丙</summary></entry>
</feed>
"""

def test_feeds_to_csv_dedupes_and_manifest(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "a.rss").write_text(RSS, encoding="utf-8")
    (src / "b.atom").write_text(ATOM, encoding="utf-8")
    (src / "bad.xml").write_text("<html><body>not a feed</body></html>", encoding="utf-8")
    (src / "note.txt").write_text("x", encoding="utf-8")
    out = tmp_path / "out" / "订阅.csv"
    m = export_feeds_csv(src, out)
    assert m["converted"] == 2 and m["entries_count"] == 3 and m["duplicates"] == 1
    assert m["failed"] == 1 and m["skipped"] == 1
    rows = list(csv.DictReader(out.read_text(encoding="utf-8").splitlines()))
    assert [r["title"] for r in rows] == ["文章甲", "文章乙", "文章丙"]
    assert rows[0]["feed_title"] == "例子频道" and rows[2]["feed_title"] == "原子频道"
    assert rows[0]["link"] == "https://example.com/a" and rows[0]["source"] == "a.rss"
    assert "2026" in rows[0]["published"]
    assert hashlib.sha256(out.read_bytes()).hexdigest() == m["output_sha256"]
    assert json.loads((out.parent / "manifest.json").read_text(encoding="utf-8"))["entries_count"] == 3

def test_rejects_output_in_source_and_wrong_suffix(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    for out in (src / "x.csv", tmp_path / "x.txt"):
        try:
            export_feeds_csv(src, out); assert False
        except ValueError:
            pass
