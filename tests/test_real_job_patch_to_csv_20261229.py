import csv, hashlib
from src.documents.patch_job import export_patch_csv

def test_patch_csv_no_content_leak(tmp_path):
    src=tmp_path/"src"; src.mkdir()
    (src/"fix.patch").write_text(
        "diff --git a/src/a.py b/src/a.py\n--- a/src/a.py\n+++ b/src/a.py\n"
        "@@ -1,2 +1,3 @@\n context\n-old SECRET\n+new SECRET\n+added\n"
        "diff --git a/new.txt b/new.txt\nnew file mode 100644\n--- /dev/null\n"
        "+++ b/new.txt\n@@ -0,0 +1 @@\n+hello SECRET\n", encoding="utf-8")
    (src/"bad.diff").write_text("not a patch SECRET\n", encoding="utf-8")
    (src/"x.txt").write_text("skip", encoding="utf-8")
    out=tmp_path/"out"/"patch.csv"
    m=export_patch_csv(src,out)
    assert m["converted"]==1 and m["failed"]==1 and m["skipped"]==1 and m["entries_count"]==2
    rows=list(csv.DictReader(out.open(encoding="utf-8")))
    assert rows[0]=={"source":"fix.patch","old_path":"src/a.py","new_path":"src/a.py",
        "change":"modified","hunks":"1","added_lines":"2","removed_lines":"1"}
    assert rows[1]["change"]=="added" and rows[1]["old_path"]=="" and rows[1]["added_lines"]=="1"
    blob=out.read_text(encoding="utf-8")+(out.parent/"manifest.json").read_text(encoding="utf-8")
    assert "SECRET" not in blob
    assert m["output_sha256"]==hashlib.sha256(out.read_bytes()).hexdigest()

def test_patch_refuses_out_in_src(tmp_path):
    src=tmp_path/"src"; src.mkdir()
    try:
        export_patch_csv(src,src/"o.csv"); assert False
    except ValueError: pass
