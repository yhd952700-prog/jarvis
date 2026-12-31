"""patrol-entry-wiring17: nbformat ipynb-check daily entry guard."""
import json

from src.gateway.text_tools_api import (
    TextToolRunRequest,
    get_catalog,
    run_tool,
)

NB = json.dumps({
    "cells": [
        {"cell_type": "markdown", "metadata": {},
         "source": "# 报价分析 secret-title"},
        {"cell_type": "code", "execution_count": 3, "metadata": {},
         "outputs": [{"output_type": "stream", "name": "stdout",
                      "text": "secret-output"}],
         "source": "print('secret-code')"},
        {"cell_type": "code", "execution_count": None, "metadata": {},
         "outputs": [], "source": "x = 1"},
        {"cell_type": "raw", "metadata": {}, "source": "raw"},
    ],
    "metadata": {"kernelspec": {"name": "python3",
                                "display_name": "Python 3",
                                "language": "python"},
                 "language_info": {"name": "python"}},
    "nbformat": 4, "nbformat_minor": 5,
})


def test_ipynb_check_in_catalog_connected():
    cat = get_catalog()
    tool = [t for t in cat["tools"] if t["id"] == "ipynb-check"]
    assert len(tool) == 1
    assert tool[0]["api_connected"] and tool[0]["frontend_connected"]
    assert tool[0]["library"] == "nbformat"
    assert cat["api_pending"] == 0
    ids = [t["id"] for t in cat["tools"]]
    assert "bib-check" in ids and "json-schema" in ids


def test_ipynb_check_runs_and_fails_closed():
    out = run_tool("ipynb-check",
                   TextToolRunRequest(text=NB, options={}))
    result = out["result"]
    assert result == {
        "cell_count": 4, "code_cell_count": 2,
        "markdown_cell_count": 1, "raw_cell_count": 1,
        "other_cell_count": 0, "output_count": 1,
        "executed_code_count": 1, "has_kernelspec": True,
        "has_language_info": True, "nbformat": 4,
        "nbformat_minor": 5}
    assert "secret" not in json.dumps(result)
    bad = ["", "not json", "{}", '{"cells": []}',
           '{"cells": [{"cell_type": "code"}],'
           ' "metadata": {}, "nbformat": 4, "nbformat_minor": 5}']
    for text in bad:
        try:
            run_tool("ipynb-check",
                     TextToolRunRequest(text=text, options={}))
        except Exception as exc:
            assert getattr(exc, "status_code", None) == 400, text
        else:
            raise AssertionError(f"bad input accepted: {text!r}")
    try:
        run_tool("ipynb-check",
                 TextToolRunRequest(text=NB, options={"bogus": 1}))
    except Exception as exc:
        assert getattr(exc, "status_code", None) == 400
    else:
        raise AssertionError("bogus options accepted")
    from src.common.ipynb_summary import summarize_ipynb

    assert summarize_ipynb("x" * 100001) is None
    assert summarize_ipynb(None) is None
