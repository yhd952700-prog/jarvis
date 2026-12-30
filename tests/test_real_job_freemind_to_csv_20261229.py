import csv, hashlib
from src.documents.freemind_job import export_freemind_csv

MM = """<map version="1.0.1">
<node TEXT="SecretRootXYZ" ID="r" LINK="https://secret.example/root">
<node TEXT="SecretChildXYZ" ID="a" FOLDED="true">
<node TEXT="SecretGrandXYZ" ID="b"/>
<icon BUILTIN="idea"/>
<arrowlink DESTINATION="c"/>
</node>
<node TEXT="" ID="c"><richcontent TYPE="NOTE"><html><body>SecretNoteXYZ</body></html></richcontent>
<attribute NAME="SecretAttrXYZ" VALUE="SecretValXYZ"/></node>
</node></map>"""
PLAIN = '<map><node TEXT="P"/></map>'

def test_freemind_csv_counts_no_value_leak(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "a.mm").write_text(MM, encoding="utf-8")
    (src / "b.mm").write_text(PLAIN, encoding="utf-8")
    (src / "bad.mm").write_text("<map><node>", encoding="utf-8")
    (src / "xxe.mm").write_text(
        '<?xml version="1.0"?><!DOCTYPE map [<!ENTITY x "SecretEntityXYZ">]>'
        '<map><node TEXT="&x;"/></map>', encoding="utf-8")
    (src / "x.txt").write_text("skip", encoding="utf-8")
    out = tmp_path / "out" / "freemind.csv"
    m = export_freemind_csv(src, out)
    assert m["converted"] == 2 and m["failed"] == 2 and m["skipped"] == 1
    rows = {r["source"]: r for r in csv.DictReader(out.open(encoding="utf-8"))}
    a = rows["a.mm"]
    assert a["node_count"] == "4"
    assert a["labelled_node_count"] == "3"
    assert a["folded_node_count"] == "1"
    assert a["linked_node_count"] == "1"
    assert a["icon_count"] == "1"
    assert a["arrowlink_count"] == "1"
    assert a["richcontent_count"] == "1"
    assert a["attribute_count"] == "1"
    assert a["max_depth"] == "3"
    assert rows["b.mm"]["node_count"] == "1"
    assert rows["b.mm"]["max_depth"] == "1"
    blob = out.read_text(encoding="utf-8") + (out.parent / "manifest.json").read_text(encoding="utf-8")
    for s in ("SecretRootXYZ", "SecretChildXYZ", "SecretGrandXYZ",
              "SecretNoteXYZ", "SecretAttrXYZ", "SecretValXYZ",
              "secret.example", "SecretEntityXYZ"):
        assert s not in blob
    assert m["output_sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()

def test_freemind_refuses_out_in_src(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    try:
        export_freemind_csv(src, src / "o.csv"); assert False
    except ValueError:
        pass
