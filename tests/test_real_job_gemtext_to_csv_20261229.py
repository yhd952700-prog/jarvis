import csv, hashlib
from src.documents.gemtext_job import export_gemtext_csv

GEM = """# SecretTitleXYZ
## SecretHeadXYZ
### SecretSubXYZ
SecretParaXYZ
=> gemini://secret.example.xyz/SecretPathXYZ SecretLinkXYZ
=> /SecretRelXYZ
* SecretItemXYZ
* second
> SecretQuoteXYZ
```
SecretCodeXYZ
# NotHeadingXYZ
```
"""
PLAIN = "## OnlyHeadXYZ\n\nHello\n"

def test_gemtext_csv_counts_no_value_leak(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "a.gmi").write_text(GEM, encoding="utf-8")
    (src / "b.gemini").write_text(PLAIN, encoding="utf-8")
    (src / "bad.gmi").write_text("<html></html>", encoding="utf-8")
    (src / "x.txt").write_text("skip", encoding="utf-8")
    out = tmp_path / "out" / "gemtext.csv"
    m = export_gemtext_csv(src, out)
    assert m["converted"] == 2 and m["failed"] == 1 and m["skipped"] == 1
    assert m["entries_count"] == 2
    rows = {r["source"]: r for r in csv.DictReader(out.open(encoding="utf-8"))}
    a = rows["a.gmi"]
    assert a["heading1_count"] == "1"
    assert a["heading2_count"] == "1"
    assert a["heading3_count"] == "1"
    assert a["link_count"] == "2"
    assert a["list_count"] == "2"
    assert a["quote_count"] == "1"
    assert a["preformatted_count"] == "1"
    assert a["text_count"] == "1"
    assert rows["b.gemini"]["heading2_count"] == "1"
    blob = out.read_text(encoding="utf-8") + (out.parent / "manifest.json").read_text(encoding="utf-8")
    for s in ("SecretTitleXYZ", "SecretHeadXYZ", "SecretSubXYZ", "SecretParaXYZ",
              "secret.example", "SecretPathXYZ", "SecretLinkXYZ", "SecretRelXYZ",
              "SecretItemXYZ", "SecretQuoteXYZ", "SecretCodeXYZ", "NotHeadingXYZ"):
        assert s not in blob
    assert m["output_sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()

def test_gemtext_refuses_out_in_src(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    try:
        export_gemtext_csv(src, src / "o.csv"); assert False
    except ValueError:
        pass
