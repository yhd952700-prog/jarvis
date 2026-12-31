import csv, hashlib
from src.documents.svg_job import export_svg_csv

def test_svg_csv_counts_no_text_or_href_leak(tmp_path):
    src=tmp_path/"src"; src.mkdir()
    (src/"a.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 100 50">'
        '<title>SECRET title</title><text>SECRET text</text>'
        '<rect x="1" y="2" width="3" height="4"/><circle cx="5" cy="5" r="2"/>'
        '<path d="M0 0 L10 10"/><image xlink:href="https://secret.example/x.png"/>'
        '<a xlink:href="https://secret.example/"><rect width="1" height="1"/></a>'
        '</svg>',encoding="utf-8")
    (src/"bad.svg").write_text("<svg></svg>",encoding="utf-8")
    (src/"x.txt").write_text("skip",encoding="utf-8")
    out=tmp_path/"out"/"svg.csv"
    m=export_svg_csv(src,out)
    assert m["converted"]==1 and m["failed"]==1 and m["skipped"]==1 and m["entries_count"]==1
    rows=list(csv.DictReader(out.open(encoding="utf-8")))
    assert rows[0]["shape_count"]=="4" and rows[0]["text_count"]=="1"
    assert rows[0]["image_count"]=="1" and rows[0]["link_count"]=="1"
    assert rows[0]["has_viewbox"]=="true"
    blob=out.read_text(encoding="utf-8")+(out.parent/"manifest.json").read_text(encoding="utf-8")
    assert "SECRET" not in blob and "secret.example" not in blob
    assert m["output_sha256"]==hashlib.sha256(out.read_bytes()).hexdigest()

def test_svg_refuses_out_in_src(tmp_path):
    src=tmp_path/"src"; src.mkdir()
    try:
        export_svg_csv(src,src/"o.csv"); assert False
    except ValueError: pass
