import csv, hashlib
from src.documents.rst_job import export_rst_csv

RST = """SecretTitleXYZ
==============

.. contents:: SecretTocXYZ

SecretSectionXYZ
----------------

Body `SecretLinkXYZ <https://secret.example/x>`_ and more.

.. image:: secret.png
   :alt: SecretAltXYZ

.. code-block:: python

    print("SecretCodeXYZ")

- item one
- item two

+------------+------------+
| a          | b          |
+============+============+
| 1          | 2          |
+------------+------------+

.. SecretCommentXYZ
   SecretSectionXYZ
   ----------------
"""
PLAIN = "OnlyTitleXYZ\n============\n\nHello\n"

def test_rst_csv_counts_no_value_leak(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "a.rst").write_text(RST, encoding="utf-8")
    (src / "b.rst").write_text(PLAIN, encoding="utf-8")
    (src / "bad.rst").write_text("<html></html>", encoding="utf-8")
    (src / "x.txt").write_text("skip", encoding="utf-8")
    out = tmp_path / "out" / "rst.csv"
    m = export_rst_csv(src, out)
    assert m["converted"] == 2 and m["failed"] == 1 and m["skipped"] == 1
    assert m["entries_count"] == 2
    rows = {r["source"]: r for r in csv.DictReader(out.open(encoding="utf-8"))}
    assert rows["a.rst"]["title_count"] == "1"
    assert rows["a.rst"]["section_count"] == "1"
    assert rows["a.rst"]["directive_count"] == "3"
    assert rows["a.rst"]["list_item_count"] == "2"
    assert rows["a.rst"]["table_count"] == "1"
    assert rows["a.rst"]["code_block_count"] == "1"
    assert rows["a.rst"]["link_count"] == "1"
    assert rows["a.rst"]["image_count"] == "1"
    assert rows["a.rst"]["has_toc"] == "true"
    assert rows["b.rst"]["section_count"] == "0"
    assert rows["b.rst"]["has_toc"] == "false"
    blob = out.read_text(encoding="utf-8") + (out.parent / "manifest.json").read_text(encoding="utf-8")
    for s in ("SecretTitleXYZ", "SecretSectionXYZ", "SecretLinkXYZ",
              "secret.example", "secret.png", "SecretAltXYZ",
              "SecretCommentXYZ", "SecretCodeXYZ", "SecretTocXYZ"):
        assert s not in blob
    assert m["output_sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()

def test_rst_refuses_out_in_src(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    try:
        export_rst_csv(src, src / "o.csv"); assert False
    except ValueError:
        pass
