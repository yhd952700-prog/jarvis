import csv, hashlib
from src.documents.tex_job import export_tex_csv

TEX = r"""\documentclass{article}
\title{SecretTitleXYZ}
\author{SecretAuthorXYZ}
\begin{document}
\section{SecretSectionXYZ}
Text \cite{secretkey1} and \citep{secretkey2}.
% \section{CommentedOutXYZ}
\subsection{SubXYZ}
\begin{figure}SecretFigureXYZ\end{figure}
\begin{table}SecretTableXYZ\end{table}
\begin{equation}x=1\end{equation}
\end{document}
"""
PLAIN = "\\begin{document}\nHello\n\\end{document}\n"

def test_tex_csv_counts_no_value_leak(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    (src / "a.tex").write_text(TEX, encoding="utf-8")
    (src / "b.tex").write_text(PLAIN, encoding="utf-8")
    (src / "bad.tex").write_text("<html></html>", encoding="utf-8")
    (src / "x.txt").write_text("skip", encoding="utf-8")
    out = tmp_path / "out" / "tex.csv"
    m = export_tex_csv(src, out)
    assert m["converted"] == 2 and m["failed"] == 1 and m["skipped"] == 1
    assert m["entries_count"] == 2
    rows = {r["source"]: r for r in csv.DictReader(out.open(encoding="utf-8"))}
    assert rows["a.tex"]["section_count"] == "1"
    assert rows["a.tex"]["subsection_count"] == "1"
    assert rows["a.tex"]["figure_count"] == "1"
    assert rows["a.tex"]["table_count"] == "1"
    assert rows["a.tex"]["equation_count"] == "1"
    assert rows["a.tex"]["citation_count"] == "2"
    assert rows["a.tex"]["has_title"] == "true"
    assert rows["a.tex"]["has_author"] == "true"
    assert rows["b.tex"]["section_count"] == "0"
    assert rows["b.tex"]["has_title"] == "false"
    blob = out.read_text(encoding="utf-8") + (out.parent / "manifest.json").read_text(encoding="utf-8")
    for s in ("SecretTitleXYZ", "SecretAuthorXYZ", "SecretSectionXYZ",
              "secretkey1", "secretkey2", "CommentedOutXYZ", "SecretFigureXYZ"):
        assert s not in blob
    assert m["output_sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()

def test_tex_refuses_out_in_src(tmp_path):
    src = tmp_path / "src"; src.mkdir()
    try:
        export_tex_csv(src, src / "o.csv"); assert False
    except ValueError:
        pass
