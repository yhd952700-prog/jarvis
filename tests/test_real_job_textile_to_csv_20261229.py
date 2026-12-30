import csv, hashlib
from src.documents.textile_job import export_textile_csv

TEXTILE = """h1. SecretTitleXYZ

p. SecretParaXYZ "SecretLinkXYZ":https://secret.example/x !secret.png(SecretAltXYZ)!

h2. SecretHeadXYZ

bq. SecretQuoteXYZ

bc. SecretCodeXYZ

* item one
* item two
# numbered one

|_. SecretColXYZ |_. B |
| 1 | 2 |

fn1. SecretFootXYZ
"""
PLAIN = "h1. OnlyHeadXYZ\n\nHello\n"

def test_textile_csv_counts_no_value_leak(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "a.textile").write_text(TEXTILE, encoding="utf-8")
    (src / "b.textile").write_text(PLAIN, encoding="utf-8")
    (src / "bad.textile").write_text("<html></html>", encoding="utf-8")
    (src / "x.txt").write_text("skip", encoding="utf-8")
    out = tmp_path / "out" / "textile.csv"
    m = export_textile_csv(src, out)
    assert m["converted"] == 2 and m["failed"] == 1 and m["skipped"] == 1
    assert m["entries_count"] == 2
    rows = {r["source"]: r for r in csv.DictReader(out.open(encoding="utf-8"))}
    assert rows["a.textile"]["heading1_count"] == "1"
    assert rows["a.textile"]["heading2_count"] == "1"
    assert rows["a.textile"]["heading3plus_count"] == "0"
    assert rows["a.textile"]["paragraph_count"] == "1"
    assert rows["a.textile"]["blockquote_count"] == "1"
    assert rows["a.textile"]["code_block_count"] == "1"
    assert rows["a.textile"]["list_item_count"] == "3"
    assert rows["a.textile"]["table_header_count"] == "1"
    assert rows["a.textile"]["link_count"] == "1"
    assert rows["a.textile"]["image_count"] == "1"
    assert rows["a.textile"]["footnote_count"] == "1"
    assert rows["b.textile"]["heading2_count"] == "0"
    blob = out.read_text(encoding="utf-8") + (out.parent / "manifest.json").read_text(encoding="utf-8")
    for s in ("SecretTitleXYZ", "SecretParaXYZ", "SecretLinkXYZ",
              "secret.example", "secret.png", "SecretAltXYZ",
              "SecretHeadXYZ", "SecretQuoteXYZ", "SecretCodeXYZ",
              "SecretColXYZ", "SecretFootXYZ"):
        assert s not in blob
    assert m["output_sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()

def test_textile_refuses_out_in_src(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    try:
        export_textile_csv(src, src / "o.csv"); assert False
    except ValueError:
        pass
