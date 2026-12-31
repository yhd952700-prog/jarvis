import csv, hashlib, json, zipfile
from src.documents.epub_job import export_epub_csv

CONTAINER = """<?xml version="1.0"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
<rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles>
</container>"""

def make_epub(path, title, creators, lang="zh-CN", chapters=2):
    items = "".join(
        f'<item id="c{i}" href="c{i}.xhtml" media-type="application/xhtml+xml"/>'
        for i in range(chapters))
    refs = "".join(f'<itemref idref="c{i}"/>' for i in range(chapters))
    creator_xml = "".join(f"<dc:creator>{c}</dc:creator>" for c in creators)
    opf = f"""<?xml version="1.0" encoding="utf-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
<dc:title>{title}</dc:title>{creator_xml}<dc:language>{lang}</dc:language>
<dc:identifier>urn:isbn:9780000000001</dc:identifier>
<dc:publisher>测试出版社</dc:publisher><dc:date>2026-01-02</dc:date>
</metadata><manifest>{items}</manifest><spine>{refs}</spine></package>"""
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("mimetype", "application/epub+zip")
        z.writestr("META-INF/container.xml", CONTAINER)
        z.writestr("OEBPS/content.opf", opf)
        for i in range(chapters):
            z.writestr(f"OEBPS/c{i}.xhtml", "<html><body>x</body></html>")

def test_epub_to_csv_and_manifest(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    make_epub(src / "a.epub", "贾维斯手册", ["张三", "李四"], chapters=3)
    make_epub(src / "b.epub", "Second Book", ["Ann"], lang="en", chapters=1)
    (src / "bad.epub").write_bytes(b"not a zip")
    with zipfile.ZipFile(src / "empty.epub", "w") as z:
        z.writestr("x.txt", "no container")
    (src / "note.txt").write_text("x", encoding="utf-8")
    out = tmp_path / "out" / "书目.csv"
    m = export_epub_csv(src, out)
    assert m["converted"] == 2 and m["books"] == 2
    assert m["failed"] == 2 and m["skipped"] == 1
    rows = list(csv.DictReader(out.read_text(encoding="utf-8").splitlines()))
    assert rows[0]["title"] == "贾维斯手册"
    assert rows[0]["creator"] == "张三; 李四"
    assert rows[0]["language"] == "zh-CN" and rows[0]["chapters"] == "3"
    assert rows[0]["publisher"] == "测试出版社" and rows[0]["source"] == "a.epub"
    assert rows[1]["title"] == "Second Book" and rows[1]["chapters"] == "1"
    assert hashlib.sha256(out.read_bytes()).hexdigest() == m["output_sha256"]
    assert json.loads((out.parent / "manifest.json").read_text(
        encoding="utf-8"))["books"] == 2

def test_rejects_output_in_source_and_wrong_suffix(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    for out in (src / "x.csv", tmp_path / "x.txt"):
        try:
            export_epub_csv(src, out); assert False
        except ValueError:
            pass
