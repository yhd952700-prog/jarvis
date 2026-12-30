import csv, hashlib
from src.documents.org_job import export_org_csv

ORG = """#+TITLE: SecretTitleXYZ
#+AUTHOR: SecretAuthorXYZ
* TODO SecretHeadXYZ :SecretTagXYZ:
SCHEDULED: <2026-01-01 Thu>
** DONE SecretSubXYZ
DEADLINE: <2026-01-02 Fri>
*** SecretDeepXYZ
- item one
- item two
| a | b |
|---+---|
| 1 | 2 |
[[https://secret.example/x][SecretLinkXYZ]]
#+BEGIN_SRC python
print("SecretCodeXYZ")
#+END_SRC
# SecretCommentXYZ * TODO fake
#+BEGIN_COMMENT
* TODO SecretCommentHeadXYZ
#+END_COMMENT
"""
PLAIN = "* OnlyHeadXYZ\nHello\n"

def test_org_csv_counts_no_value_leak(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "a.org").write_text(ORG, encoding="utf-8")
    (src / "b.org").write_text(PLAIN, encoding="utf-8")
    (src / "bad.org").write_text("<html></html>", encoding="utf-8")
    (src / "x.txt").write_text("skip", encoding="utf-8")
    out = tmp_path / "out" / "org.csv"
    m = export_org_csv(src, out)
    assert m["converted"] == 2 and m["failed"] == 1 and m["skipped"] == 1
    assert m["entries_count"] == 2
    rows = {r["source"]: r for r in csv.DictReader(out.open(encoding="utf-8"))}
    assert rows["a.org"]["headline1_count"] == "1"
    assert rows["a.org"]["headline2_count"] == "1"
    assert rows["a.org"]["headline3plus_count"] == "1"
    assert rows["a.org"]["todo_count"] == "1"
    assert rows["a.org"]["done_count"] == "1"
    assert rows["a.org"]["scheduled_count"] == "1"
    assert rows["a.org"]["deadline_count"] == "1"
    assert rows["a.org"]["list_item_count"] == "2"
    assert rows["a.org"]["table_count"] == "1"
    assert rows["a.org"]["src_block_count"] == "1"
    assert rows["a.org"]["link_count"] == "1"
    assert rows["a.org"]["has_title"] == "true"
    assert rows["a.org"]["has_author"] == "true"
    assert rows["b.org"]["headline2_count"] == "0"
    assert rows["b.org"]["has_title"] == "false"
    blob = out.read_text(encoding="utf-8") + (out.parent / "manifest.json").read_text(encoding="utf-8")
    for s in ("SecretTitleXYZ", "SecretAuthorXYZ", "SecretHeadXYZ",
              "SecretTagXYZ", "SecretSubXYZ", "SecretDeepXYZ",
              "secret.example", "SecretLinkXYZ", "SecretCodeXYZ",
              "SecretCommentXYZ", "SecretCommentHeadXYZ", "2026-01-01"):
        assert s not in blob
    assert m["output_sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()

def test_org_refuses_out_in_src(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    try:
        export_org_csv(src, src / "o.csv"); assert False
    except ValueError:
        pass
