import csv, hashlib, json
from src.documents.ipynb_job import export_ipynb_csv

NB = {
    "cells": [
        {"cell_type": "markdown", "metadata": {}, "source": ["# SecretTitleXYZ"]},
        {"cell_type": "code", "execution_count": 3, "metadata": {},
         "outputs": [{"output_type": "stream", "name": "stdout",
                      "text": ["SecretOutputXYZ"]}],
         "source": ["print('SecretCodeXYZ')"]},
        {"cell_type": "code", "execution_count": None, "metadata": {},
         "outputs": [], "source": ["x = 'SecretCodeTwoXYZ'"]},
        {"cell_type": "raw", "metadata": {}, "source": ["SecretRawXYZ"]},
        {"cell_type": "heading", "metadata": {}, "source": ["SecretHeadXYZ"]},
    ],
    "metadata": {"kernelspec": {"display_name": "SecretKernelXYZ",
                                "language": "python", "name": "python3"},
                 "language_info": {"name": "SecretLangXYZ"}},
    "nbformat": 4, "nbformat_minor": 5,
}
PLAIN = {"cells": [{"cell_type": "code", "execution_count": 1,
                    "metadata": {}, "outputs": [], "source": ["1+1"]}],
         "metadata": {}, "nbformat": 4, "nbformat_minor": 2}

def test_ipynb_csv_counts_no_value_leak(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "a.ipynb").write_text(json.dumps(NB), encoding="utf-8")
    (src / "b.ipynb").write_text(json.dumps(PLAIN), encoding="utf-8")
    (src / "bad.ipynb").write_text('{"cells": "nope"}', encoding="utf-8")
    (src / "junk.ipynb").write_text("not json", encoding="utf-8")
    (src / "x.txt").write_text("skip", encoding="utf-8")
    out = tmp_path / "out" / "ipynb.csv"
    m = export_ipynb_csv(src, out)
    assert m["converted"] == 2 and m["failed"] == 2 and m["skipped"] == 1
    assert m["entries_count"] == 2
    rows = {r["source"]: r for r in csv.DictReader(out.open(encoding="utf-8"))}
    a = rows["a.ipynb"]
    assert a["cell_count"] == "5"
    assert a["code_cell_count"] == "2"
    assert a["markdown_cell_count"] == "1"
    assert a["raw_cell_count"] == "1"
    assert a["other_cell_count"] == "1"
    assert a["output_count"] == "1"
    assert a["executed_code_count"] == "1"
    assert a["has_kernelspec"] == "1"
    assert a["has_language_info"] == "1"
    assert a["nbformat"] == "4" and a["nbformat_minor"] == "5"
    assert rows["b.ipynb"]["has_kernelspec"] == "0"
    blob = out.read_text(encoding="utf-8") + (out.parent / "manifest.json").read_text(encoding="utf-8")
    for s in ("SecretTitleXYZ", "SecretOutputXYZ", "SecretCodeXYZ",
              "SecretCodeTwoXYZ", "SecretRawXYZ", "SecretHeadXYZ",
              "SecretKernelXYZ", "SecretLangXYZ"):
        assert s not in blob
    assert m["output_sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()

def test_ipynb_refuses_out_in_src(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    try:
        export_ipynb_csv(src, src / "o.csv"); assert False
    except ValueError:
        pass
