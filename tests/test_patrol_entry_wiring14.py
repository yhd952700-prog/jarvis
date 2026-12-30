"""patrol-entry-wiring14: unidiff diff-summary daily entry guard."""
from src.gateway.text_tools_api import (
    TextToolRunRequest,
    get_catalog,
    run_tool,
)

PATCH = (
    "--- a/price.txt\n+++ b/price.txt\n@@ -1 +1 @@\n"
    "-old secret line\n+new line\n"
    "--- /dev/null\n+++ b/added.txt\n@@ -0,0 +1 @@\n+hello\n"
)


def test_diff_summary_in_catalog_connected():
    cat = get_catalog()
    tool = [t for t in cat["tools"] if t["id"] == "diff-summary"]
    assert len(tool) == 1
    assert tool[0]["api_connected"] and tool[0]["frontend_connected"]
    assert tool[0]["library"] == "unidiff"
    assert cat["api_pending"] == 0


def test_diff_summary_runs_and_fails_closed():
    out = run_tool("diff-summary",
                   TextToolRunRequest(text=PATCH, options={}))
    result = out["result"]
    assert result["files"] == 2
    assert result["added_lines"] == 2
    assert result["removed_lines"] == 1
    assert result["entries"][0] == {
        "old_path": "price.txt", "new_path": "price.txt",
        "change": "modified", "hunks": 1,
        "added_lines": 1, "removed_lines": 1}
    assert result["entries"][1]["change"] == "added"
    assert "secret" not in str(result)
    bad = ["", "not a diff at all", "@@ bad @@\n+x\n"]
    for text in bad:
        try:
            run_tool("diff-summary",
                     TextToolRunRequest(text=text, options={}))
        except Exception as exc:
            assert getattr(exc, "status_code", None) == 400, text
        else:
            raise AssertionError(f"bad input accepted: {text!r}")
    try:
        run_tool("diff-summary",
                 TextToolRunRequest(text=PATCH, options={"bogus": 1}))
    except Exception as exc:
        assert getattr(exc, "status_code", None) == 400
    else:
        raise AssertionError("bogus options accepted")
    from src.common.diff_summary import summarize_patch

    assert summarize_patch("x" * 100001) is None
    assert summarize_patch(None) is None
