import csv, hashlib, io, json
from src.documents.contacts_job import export_contacts_csv

VCF = ("BEGIN:VCARD\r\nVERSION:3.0\r\nFN:张三\r\nORG:鎏灏国际\r\nTITLE:经理\r\n"
       "TEL;TYPE=CELL:+852 9871 8421\r\nTEL;TYPE=WORK:+86 755 1234\r\n"
       "EMAIL:zhang@example.com\r\nEND:VCARD\r\n"
       "BEGIN:VCARD\r\nVERSION:3.0\r\nFN:李四, Jr.\r\nEMAIL:li@example.com\r\nEND:VCARD\r\n")

def test_vcf_folder_to_csv_real(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "联系人2026.vcf").write_text(VCF, encoding="utf-8")
    (src / "坏卡.vcf").write_bytes(b"not a vcard at all \x00\x01")
    (src / "跳过.txt").write_text("x", encoding="utf-8")
    out = tmp_path / "out" / "contacts.csv"
    m = export_contacts_csv(src, out)
    assert m["converted"] == 1 and m["contacts"] == 2
    assert m["failed"] == 1 and m["skipped"] == 1
    rows = list(csv.reader(io.StringIO(out.read_text(encoding="utf-8"))))
    assert rows[0] == ["name", "phones", "emails", "org", "title", "source"]
    assert rows[1] == ["张三", "+852 9871 8421; +86 755 1234",
                       "zhang@example.com", "鎏灏国际", "经理", "联系人2026.vcf"]
    assert rows[2][0] == "李四, Jr." and rows[2][2] == "li@example.com"
    man = json.loads((out.parent / "manifest.json").read_text(encoding="utf-8"))
    assert man["output_sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()
    entry = [e for e in man["entries"] if e["status"] == "converted"][0]
    assert entry["contacts"] == 2
    assert entry["source_sha256"] == hashlib.sha256((src / "联系人2026.vcf").read_bytes()).hexdigest()

def test_contacts_to_csv_rejects_out_inside_src(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    try:
        export_contacts_csv(src, src / "out.csv"); assert False
    except ValueError:
        pass
