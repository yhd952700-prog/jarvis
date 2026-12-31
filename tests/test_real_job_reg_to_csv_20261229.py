import csv, hashlib
from src.documents.reg_job import export_reg_csv

def test_reg_csv_no_value_leak(tmp_path):
    src=tmp_path/"src"; src.mkdir()
    text=("Windows Registry Editor Version 5.00\r\n\r\n"
          "[HKEY_CURRENT_USER\\Software\\Alpha]\r\n"
          '"Token"="SECRET123"\r\n'
          '"Count"=dword:0000002a\r\n'
          '@="DefaultVal"\r\n'
          '"Old"=-\r\n\r\n'
          "[-HKEY_CURRENT_USER\\Software\\Gone]\r\n")
    (src/"a.reg").write_bytes(text.encode("utf-16"))
    (src/"bad.reg").write_bytes(b"\xff\xfe\x00")
    (src/"x.txt").write_text("skip",encoding="utf-8")
    out=tmp_path/"out"/"reg.csv"
    m=export_reg_csv(src,out)
    assert m["converted"]==1 and m["failed"]==1 and m["skipped"]==1 and m["entries_count"]==5
    rows=list(csv.DictReader(out.open(encoding="utf-8")))
    assert rows[0]=={"source":"a.reg","key_path":"HKEY_CURRENT_USER\\Software\\Alpha","value_name":"Token","value_type":"string","action":"set"}
    assert rows[1]["value_type"]=="dword" and rows[2]["value_name"]=="(default)"
    assert rows[3]["action"]=="delete_value" and rows[4]["action"]=="delete_key"
    blob=out.read_text(encoding="utf-8")+(out.parent/"manifest.json").read_text(encoding="utf-8")
    assert "SECRET123" not in blob and "DefaultVal" not in blob
    assert m["output_sha256"]==hashlib.sha256(out.read_bytes()).hexdigest()

def test_reg_refuses_out_in_src(tmp_path):
    src=tmp_path/"src"; src.mkdir()
    try:
        export_reg_csv(src,src/"o.csv"); assert False
    except ValueError: pass
