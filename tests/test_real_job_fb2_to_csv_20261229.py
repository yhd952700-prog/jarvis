import csv, hashlib
from src.documents.fb2_job import export_fb2_csv

def test_fb2_csv_counts_no_value_leak(tmp_path):
    src=tmp_path/"src"; src.mkdir()
    (src/"a.fb2").write_text(
        '<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0" '
        'xmlns:l="http://www.w3.org/1999/xlink">'
        '<description><title-info><genre>SecretGenreXYZ</genre>'
        '<author><first-name>SecretAuthorXYZ</first-name></author>'
        '<book-title>SecretTitleXYZ</book-title><lang>zh</lang></title-info></description>'
        '<body><section><title><p>SecretChapterXYZ</p></title>'
        '<p>SecretBodyOne</p><p>See <a l:href="https://secret.example/x">link</a></p>'
        '<image l:href="#cover"/></section>'
        '<section><p>SecretBodyTwo</p></section></body>'
        '<binary id="cover" content-type="image/jpeg">U0VDUkVU</binary>'
        '</FictionBook>',encoding="utf-8")
    (src/"bad.fb2").write_text("<FictionBook></FictionBook>",encoding="utf-8")
    (src/"x.txt").write_text("skip",encoding="utf-8")
    out=tmp_path/"out"/"fb2.csv"
    m=export_fb2_csv(src,out)
    assert m["converted"]==1 and m["failed"]==1 and m["skipped"]==1 and m["entries_count"]==1
    rows=list(csv.DictReader(out.open(encoding="utf-8")))
    assert rows[0]["section_count"]=="2"
    assert rows[0]["paragraph_count"]=="4"
    assert rows[0]["image_count"]=="1"
    assert rows[0]["link_count"]=="1"
    assert rows[0]["binary_count"]=="1"
    assert rows[0]["has_author"]=="true" and rows[0]["has_genre"]=="true"
    blob=out.read_text(encoding="utf-8")+(out.parent/"manifest.json").read_text(encoding="utf-8")
    for s in ("SecretGenreXYZ","SecretAuthorXYZ","SecretTitleXYZ","SecretChapterXYZ","SecretBodyOne","secret.example","U0VDUkVU"):
        assert s not in blob
    assert m["output_sha256"]==hashlib.sha256(out.read_bytes()).hexdigest()

def test_fb2_refuses_out_in_src(tmp_path):
    src=tmp_path/"src"; src.mkdir()
    try:
        export_fb2_csv(src,src/"o.csv"); assert False
    except ValueError: pass
