import hashlib, json
from src.documents.contacts_merge_job import merge_contacts

CARD = "BEGIN:VCARD\r\nVERSION:3.0\r\nFN:{name}\r\nUID:{uid}\r\nEMAIL:{email}\r\nTEL:{tel}\r\nEND:VCARD\r\n"

def test_merge_dedupes_and_manifest(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "a.vcf").write_text(CARD.format(name="张三", uid="u1", email="a@x.com", tel="111") + CARD.format(name="李四", uid="u2", email="b@x.com", tel="222"), encoding="utf-8")
    (src / "b.vcf").write_text(CARD.format(name="张三副本", uid="u1", email="a@x.com", tel="111"), encoding="utf-8")
    (src / "bad.vcf").write_text("not a card", encoding="utf-8")
    (src / "note.txt").write_text("x", encoding="utf-8")
    out = tmp_path / "out" / "合并.vcf"
    m = merge_contacts(src, out)
    assert m["converted"] == 2 and m["contacts"] == 2 and m["duplicates"] == 1
    assert m["failed"] == 1 and m["skipped"] == 1
    body = out.read_bytes()
    assert body.count(b"BEGIN:VCARD") == 2 and "张三".encode() in body and "张三副本".encode() not in body
    assert hashlib.sha256(body).hexdigest() == m["output_sha256"]
    assert json.loads((out.parent / "manifest.json").read_text(encoding="utf-8"))["contacts"] == 2

def test_rejects_output_in_source_and_wrong_suffix(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    for out in (src / "x.vcf", tmp_path / "x.csv"):
        try:
            merge_contacts(src, out); assert False
        except ValueError:
            pass
