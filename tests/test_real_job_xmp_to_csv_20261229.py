import csv, hashlib
from src.documents.xmp_job import export_xmp_csv

def test_xmp_csv_counts_no_value_leak(tmp_path):
    src=tmp_path/"src"; src.mkdir()
    (src/"a.xmp").write_text(
        '<x:xmpmeta xmlns:x="adobe:ns:meta/">'
        '<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/" '
        'xmlns:photoshop="http://ns.adobe.com/photoshop/1.0/">'
        '<rdf:Description rdf:about="" dc:title="SecretTitleXYZ" photoshop:Headline="SecretHeadXYZ">'
        '<dc:subject><rdf:Bag><rdf:li>SecretKeyword1</rdf:li><rdf:li>SecretKeyword2</rdf:li></rdf:Bag></dc:subject>'
        '<dc:creator><rdf:Seq><rdf:li>SecretAuthorXYZ</rdf:li></rdf:Seq></dc:creator>'
        '</rdf:Description>'
        '<rdf:Description rdf:about="secret/path/photo.jpg">'
        '<dc:description><rdf:Alt><rdf:li xml:lang="x-default">SecretCaptionXYZ</rdf:li></rdf:Alt></dc:description>'
        '</rdf:Description>'
        '</rdf:RDF></x:xmpmeta>',encoding="utf-8")
    (src/"bad.xmp").write_text("<x:xmpmeta></x:xmpmeta>",encoding="utf-8")
    (src/"x.txt").write_text("skip",encoding="utf-8")
    out=tmp_path/"out"/"xmp.csv"
    m=export_xmp_csv(src,out)
    assert m["converted"]==1 and m["failed"]==1 and m["skipped"]==1 and m["entries_count"]==1
    rows=list(csv.DictReader(out.open(encoding="utf-8")))
    assert rows[0]["description_count"]=="2"
    assert rows[0]["property_count"]=="5"
    assert rows[0]["list_item_count"]=="4"
    assert rows[0]["has_subject"]=="true" and rows[0]["has_creator"]=="true"
    blob=out.read_text(encoding="utf-8")+(out.parent/"manifest.json").read_text(encoding="utf-8")
    for s in ("SecretTitleXYZ","SecretHeadXYZ","SecretKeyword1","SecretAuthorXYZ","SecretCaptionXYZ","secret/path"):
        assert s not in blob
    assert m["output_sha256"]==hashlib.sha256(out.read_bytes()).hexdigest()

def test_xmp_refuses_out_in_src(tmp_path):
    src=tmp_path/"src"; src.mkdir()
    try:
        export_xmp_csv(src,src/"o.csv"); assert False
    except ValueError: pass
