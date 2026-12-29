import csv, hashlib, io, json
from email.message import EmailMessage
from src.documents.mail_job import export_mail_csv

def _eml(subject, body, attach=False):
    m = EmailMessage()
    m["From"] = "叶宏达 <king@example.com>"
    m["To"] = "team@example.com"
    m["Subject"] = subject
    m["Date"] = "Tue, 29 Dec 2026 09:30:00 +0800"
    m["Message-ID"] = "<m1@example.com>"
    m.set_content(body)
    if attach:
        m.add_attachment(b"hello", maintype="text", subtype="plain", filename="报价.txt")
    return m.as_bytes()

def test_eml_folder_to_csv_real(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "询盘2026.eml").write_bytes(_eml("新年询盘", "你好，请报价。\n第二行。", attach=True))
    (src / "坏邮件.eml").write_bytes(b"\x00\x01 not mail at all \xff\xfe")
    (src / "跳过.txt").write_text("x", encoding="utf-8")
    out = tmp_path / "out" / "mail.csv"
    m = export_mail_csv(src, out)
    assert m["converted"] == 1 and m["messages"] == 1
    assert m["failed"] == 1 and m["skipped"] == 1
    rows = list(csv.reader(io.StringIO(out.read_text(encoding="utf-8"))))
    assert rows[0] == ["date", "from", "to", "subject", "attachments", "snippet", "message_id", "source"]
    assert "2026-12-29" in rows[1][0] and "09:30" in rows[1][0]
    assert "king@example.com" in rows[1][1] and "team@example.com" in rows[1][2]
    assert rows[1][3] == "新年询盘" and rows[1][4] == "1"
    assert "请报价" in rows[1][5] and rows[1][6] == "<m1@example.com>"
    man = json.loads((out.parent / "manifest.json").read_text(encoding="utf-8"))
    assert man["output_sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()

def test_mail_to_csv_rejects_out_inside_src(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    try:
        export_mail_csv(src, src / "out.csv"); assert False
    except ValueError:
        pass
