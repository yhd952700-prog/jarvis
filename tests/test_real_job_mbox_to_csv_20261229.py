import csv, hashlib, json
from src.documents.mbox_job import export_mbox_csv

MBOX = """From alice@example.com Mon Dec 29 09:00:00 2026
From: Alice <alice@example.com>
To: bob@example.com
Subject: =?UTF-8?B?5Lya6K6u57qq6KaB?=
Date: Mon, 29 Dec 2026 09:00:00 +0800
Message-ID: <m1@example.com>
Content-Type: multipart/mixed; boundary="BB"

--BB
Content-Type: text/plain; charset="utf-8"

正文秘密不导出 SECRET_BODY
--BB
Content-Type: application/pdf; name="a.pdf"
Content-Disposition: attachment; filename="a.pdf"

JVBERi0=
--BB--

From bob@example.com Mon Dec 29 10:00:00 2026
From: bob@example.com
To: alice@example.com
Subject: Re: hello
Date: Mon, 29 Dec 2026 10:00:00 +0800
Message-ID: <m2@example.com>

hi

From alice@example.com Mon Dec 29 11:00:00 2026
From: Alice <alice@example.com>
To: bob@example.com
Subject: duplicate copy
Date: Mon, 29 Dec 2026 11:00:00 +0800
Message-ID: <m1@example.com>

dup
"""


def test_mbox_to_csv_and_manifest(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "a.mbox").write_text(MBOX, encoding="utf-8")
    (src / "bad.mbox").write_text("not a mailbox at all\n", encoding="utf-8")
    (src / "note.txt").write_text("x", encoding="utf-8")
    out = tmp_path / "out" / "邮件包.csv"
    m = export_mbox_csv(src, out)
    assert m["converted"] == 1 and m["messages"] == 2
    assert m["duplicates"] == 1
    assert m["failed"] == 1 and m["skipped"] == 1
    text = out.read_text(encoding="utf-8")
    assert "SECRET_BODY" not in text
    rows = list(csv.DictReader(text.splitlines()))
    assert rows[0]["subject"] == "会议纪要"
    assert rows[0]["from"] == "Alice <alice@example.com>"
    assert rows[0]["attachments"] == "1"
    assert rows[0]["message_id"] == "<m1@example.com>"
    assert rows[1]["subject"] == "Re: hello"
    assert rows[1]["source"] == "a.mbox"
    assert hashlib.sha256(out.read_bytes()).hexdigest() == m["output_sha256"]
    assert json.loads((out.parent / "manifest.json").read_text(
        encoding="utf-8"))["messages"] == 2


def test_rejects_output_in_source_and_wrong_suffix(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    for out in (src / "x.csv", tmp_path / "x.txt"):
        try:
            export_mbox_csv(src, out); assert False
        except ValueError:
            pass
