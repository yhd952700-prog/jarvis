"""patrol-entry-wiring27: pylatexenc tex-check guard."""
import json

from src.gateway.text_tools_api import (
    TextToolRunRequest,
    get_catalog,
    run_tool,
)

TEX = (
    "\\documentclass{article}\n"
    "\\title{Secret Title}\n"
    "\\author{Secret Author}\n"
    "\\begin{document}\n"
    "\\section{Secret Section}\n"
    "Secret body \\cite{secretkey}.\n"
    "\\subsection{Secret Sub}\n"
    "\\begin{figure}Secret fig\\end{figure}\n"
    "\\begin{table}Secret tab\\end{table}\n"
    "\\begin{equation}x=1\\end{equation}\n"
    "\\end{document}\n"
)


def test_tex_check_in_catalog_connected():
    cat = get_catalog()
    tool = [t for t in cat["tools"] if t["id"] == "tex-check"]
    assert len(tool) == 1
    assert tool[0]["api_connected"] and tool[0]["frontend_connected"]
    assert tool[0]["library"] == "pylatexenc"
    assert cat["api_pending"] == 0
    ids = [t["id"] for t in cat["tools"]]
    assert "creole-check" in ids and "latex-mathml" in ids


def test_tex_check_runs_and_fails_closed():
    out = run_tool("tex-check",
                   TextToolRunRequest(text=TEX, options={}))
    result = out["result"]
    assert result["section_count"] == 1
    assert result["subsection_count"] == 1
    assert result["figure_count"] == 1
    assert result["table_count"] == 1
    assert result["equation_count"] == 1
    assert result["citation_count"] == 1
    assert result["has_title"] is True
    assert result["has_author"] is True
    assert "Secret" not in json.dumps(result)
    assert "secret" not in json.dumps(result)
    for text in ["", "hello world", "\\section{Only}\n\nprose"]:
        try:
            run_tool("tex-check",
                     TextToolRunRequest(text=text, options={}))
        except Exception as exc:
            assert getattr(exc, "status_code", None) == 400, text
        else:
            raise AssertionError(f"bad input accepted: {text!r}")
    try:
        run_tool("tex-check",
                 TextToolRunRequest(text=TEX, options={"bogus": 1}))
    except Exception as exc:
        assert getattr(exc, "status_code", None) == 400
    else:
        raise AssertionError("bogus options accepted")
    from src.common.tex_summary import summarize_tex

    assert summarize_tex(TEX + "x" * 1000001) is None
    assert summarize_tex(None) is None
