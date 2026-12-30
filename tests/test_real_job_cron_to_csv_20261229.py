import csv, hashlib
from src.documents.cron_job import export_cron_csv

def test_cron_csv_no_command_leak(tmp_path):
    src=tmp_path/"src"; src.mkdir()
    (src/"jobs.crontab").write_text(
        "# comment\nSHELL=/bin/sh\n"
        "30 2 * * 1-5 /usr/bin/backup --token SECRET123\n"
        "@daily /opt/clean SECRET456\n"
        "*/15 * * * * root /usr/bin/sysjob\n", encoding="utf-8")
    (src/"bad.crontab").write_text("not cron\n", encoding="utf-8")
    (src/"x.txt").write_text("skip", encoding="utf-8")
    out=tmp_path/"out"/"cron.csv"
    m=export_cron_csv(src,out)
    assert m["converted"]==1 and m["failed"]==1 and m["skipped"]==1 and m["entries_count"]==3
    rows=list(csv.DictReader(out.open(encoding="utf-8")))
    assert rows[0]=={"source":"jobs.crontab","schedule":"30 2 * * 1-5","kind":"fields","has_command":"true"}
    assert rows[1]["schedule"]=="@daily" and rows[1]["kind"]=="shortcut"
    blob=out.read_text(encoding="utf-8")+(out.parent/"manifest.json").read_text(encoding="utf-8")
    assert "SECRET123" not in blob and "SECRET456" not in blob and "backup" not in blob
    assert m["output_sha256"]==hashlib.sha256(out.read_bytes()).hexdigest()

def test_cron_refuses_out_in_src(tmp_path):
    src=tmp_path/"src"; src.mkdir()
    try:
        export_cron_csv(src,src/"o.csv"); assert False
    except ValueError: pass
