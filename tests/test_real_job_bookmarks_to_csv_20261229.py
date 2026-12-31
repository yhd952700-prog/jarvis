import csv, hashlib, json
from src.documents.bookmarks_job import export_bookmarks_csv

EXPORT = """<!DOCTYPE NETSCAPE-Bookmark-file-1>
<META HTTP-EQUIV="Content-Type" CONTENT="text/html; charset=UTF-8">
<TITLE>Bookmarks</TITLE><H1>Bookmarks</H1>
<DL><p>
    <DT><H3 ADD_DATE="1700000000">工作</H3>
    <DL><p>
        <DT><A HREF="https://example.com/a" ADD_DATE="1700000100">例子甲</A>
        <DT><H3>子夹</H3>
        <DL><p>
            <DT><A HREF="https://example.com/b">例子乙</A>
        </DL><p>
    </DL><p>
    <DT><A HREF="https://example.com/a">例子甲副本</A>
    <DT><A HREF="https://example.com/c" ADD_DATE="1700000200">例子丙</A>
</DL><p>
"""

def test_bookmarks_to_csv_dedupes_folders_and_manifest(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "chrome.html").write_text(EXPORT, encoding="utf-8")
    (src / "bad.html").write_text("<html><body>no links</body></html>", encoding="utf-8")
    (src / "note.txt").write_text("x", encoding="utf-8")
    out = tmp_path / "out" / "书签.csv"
    m = export_bookmarks_csv(src, out)
    assert m["converted"] == 1 and m["bookmarks"] == 3 and m["duplicates"] == 1
    assert m["failed"] == 1 and m["skipped"] == 1
    rows = list(csv.DictReader(out.read_text(encoding="utf-8").splitlines()))
    assert [r["title"] for r in rows] == ["例子甲", "例子乙", "例子丙"]
    assert rows[0]["folder"] == "工作" and rows[1]["folder"] == "工作/子夹"
    assert rows[2]["folder"] == "" and rows[0]["add_date"] == "1700000100"
    assert rows[0]["source"] == "chrome.html"
    assert hashlib.sha256(out.read_bytes()).hexdigest() == m["output_sha256"]
    assert json.loads((out.parent / "manifest.json").read_text(encoding="utf-8"))["bookmarks"] == 3

def test_rejects_output_in_source_and_wrong_suffix(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    for out in (src / "x.csv", tmp_path / "x.txt"):
        try:
            export_bookmarks_csv(src, out); assert False
        except ValueError:
            pass
