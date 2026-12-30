import csv, hashlib
from src.documents.drawio_job import export_drawio_csv

DRAWIO = """<mxfile host="SecretHostXYZ" modified="2026-01-01" agent="SecretAgentXYZ" version="24.0">
<diagram id="d1" name="SecretPageXYZ"><mxGraphModel><root>
<mxCell id="0"/><mxCell id="1" parent="0"/>
<mxCell id="2" value="SecretLabelXYZ" style="rounded=1" vertex="1" parent="1"><mxGeometry x="10" y="10" width="80" height="40" as="geometry"/></mxCell>
<mxCell id="3" value="SecretNodeXYZ" vertex="1" parent="1"><mxGeometry x="200" y="10" width="80" height="40" as="geometry"/></mxCell>
<mxCell id="4" value="SecretEdgeXYZ" edge="1" parent="1" source="2" target="3"><mxGeometry relative="1" as="geometry"/></mxCell>
<mxCell id="5" value="" vertex="1" parent="1"/>
<object label="SecretObjectXYZ" link="https://secret.example/xyz"><mxCell id="6" vertex="1" parent="1"/></object>
</root></mxGraphModel></diagram>
<diagram id="d2" name="SecretPageTwoXYZ"><mxGraphModel><root>
<mxCell id="0"/><mxCell id="1" parent="0"/>
<mxCell id="2" value="SecretOtherXYZ" vertex="1" parent="1"/>
</root></mxGraphModel></diagram>
</mxfile>"""
PLAIN = """<mxfile><diagram name="P"><mxGraphModel><root>
<mxCell id="0"/><mxCell id="1" parent="0"/>
</root></mxGraphModel></diagram></mxfile>"""
COMPRESSED = """<mxfile><diagram name="SecretCompressedXYZ">aGVsbG8=</diagram></mxfile>"""

def test_drawio_csv_counts_no_value_leak(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "a.drawio").write_text(DRAWIO, encoding="utf-8")
    (src / "b.drawio").write_text(PLAIN, encoding="utf-8")
    (src / "c.drawio").write_text(COMPRESSED, encoding="utf-8")
    (src / "bad.drawio").write_text("<mxfile><diagram>", encoding="utf-8")
    (src / "xxe.drawio").write_text(
        '<?xml version="1.0"?><!DOCTYPE mxfile [<!ENTITY x "SecretEntityXYZ">]>'
        "<mxfile><diagram name=\"&x;\"/></mxfile>", encoding="utf-8")
    (src / "x.txt").write_text("skip", encoding="utf-8")
    out = tmp_path / "out" / "drawio.csv"
    m = export_drawio_csv(src, out)
    assert m["converted"] == 3 and m["failed"] == 2 and m["skipped"] == 1
    assert m["entries_count"] == 3
    rows = {r["source"]: r for r in csv.DictReader(out.open(encoding="utf-8"))}
    a = rows["a.drawio"]
    assert a["diagram_count"] == "2"
    assert a["cell_count"] == "10"
    assert a["vertex_count"] == "5"
    assert a["edge_count"] == "1"
    assert a["labelled_cell_count"] == "5"
    assert a["object_count"] == "1"
    assert a["compressed_diagram_count"] == "0"
    assert a["has_host"] == "1"
    assert rows["b.drawio"]["vertex_count"] == "0"
    assert rows["b.drawio"]["has_host"] == "0"
    assert rows["c.drawio"]["compressed_diagram_count"] == "1"
    assert rows["c.drawio"]["cell_count"] == "0"
    blob = out.read_text(encoding="utf-8") + (out.parent / "manifest.json").read_text(encoding="utf-8")
    for s in ("SecretHostXYZ", "SecretAgentXYZ", "SecretPageXYZ",
              "SecretLabelXYZ", "SecretNodeXYZ", "SecretEdgeXYZ",
              "SecretObjectXYZ", "secret.example", "SecretPageTwoXYZ",
              "SecretOtherXYZ", "SecretCompressedXYZ", "SecretEntityXYZ"):
        assert s not in blob
    assert m["output_sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()

def test_drawio_refuses_out_in_src(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    try:
        export_drawio_csv(src, src / "o.csv"); assert False
    except ValueError:
        pass
