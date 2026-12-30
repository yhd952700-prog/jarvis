"""patrol-entry-wiring2: fontTools font-check daily entry guard."""
import base64

from src.gateway.text_tools_api import TextToolRunRequest, get_catalog, run_tool

_EXAMPLE_B64 = "AAEAAAAKAIAAAwAgT1MvMmjIYlEAAAFoAAAAYGNtYXAAEQVWAAAByAAAADBnbHlmFlGcGQAAAKwAAAAwaGVhZBMZkjsAAAEEAAAANmhoZWEHdQI8AAABRAAAACRobXR4BE0AlAAAATwAAAAIbG9jYQAYAAAAAAD8AAAABm1heHAABgAkAAAA3AAAACBuYW1lIPA6bwAAAfgAAAGecG9zdP+fADIAAAOYAAAAIAACAGIAAAIyAsoABgAJAAAzETMBFSERESEBYloBdv6KAQb++gLK/o5M/vQBWAEDAAABAAAAAgAjAAMAAAAAAAEAAAAAAAAAAAAAAAAAAAAAAAAAAAAYAAAAAQAAAAIAACgw9D1fDzz1AAMD6AAAAADUr7rSAAAAANwLk70ABf/wA0EC2QAAAAYAAgAAAAAAAAH0ADICWQBiAAEAAAQt/tsAAANZAAUABQNBAAEAAAAAAAAAAAAAAAAAAAACAAQCVAGQAAUAAAKKAlgAAABLAooCWAAAAV4AMgFCAAACCwUCBAUEAgIEAAAAAAIAAAAAAAAAAgAAAEdPT0cBQP////8ELf7bAAAELQElAAAAAQAAAAACGALKAAAAIAAAAAAAAgAAAAQAAAAUAAMACgAAABQADAAAAAAAHAAAAAAAAAABAAECgAABAoAAAAABAAAABwBaAAMAAQQJAAAAXgAAAAMAAQQJAAEAIABeAAMAAQQJAAIADgB+AAMAAQQJAAMAQgCMAAMAAQQJAAQAMADOAAMAAQQJAAUAGgD+AAMAAQQJAAYALAEYAEMAbwBwAHkAcgBpAGcAaAB0ACAAMgAwADEANwAgAEcAbwBvAGcAbABlACAASQBuAGMALgAgAEEAbABsACAAUgBpAGcAaAB0AHMAIABSAGUAcwBlAHIAdgBlAGQALgBOAG8AdABvACAAUwBhAG4AcwAgAEwAeQBjAGkAYQBuAFIAZQBnAHUAbABhAHIAMgAuADAAMAAwADsARwBPAE8ARwA7AE4AbwB0AG8AUwBhAG4AcwBMAHkAYwBpAGEAbgAtAFIAZQBnAHUAbABhAHIATgBvAHQAbwAgAFMAYQBuAHMAIABMAHkAYwBpAGEAbgAgAFIAZQBnAHUAbABhAHIAVgBlAHIAcwBpAG8AbgAgADIALgAwADAAMABOAG8AdABvAFMAYQBuAHMATAB5AGMAaQBhAG4ALQBSAGUAZwB1AGwAYQByAAAAAwAAAAAAAP+cADIAAAAAAAAAAAAAAAAAAAAAAAAAAA=="


def test_font_check_in_catalog_connected():
    cat = get_catalog()
    tool = [t for t in cat["tools"] if t["id"] == "font-check"]
    assert len(tool) == 1
    assert tool[0]["api_connected"] and tool[0]["frontend_connected"]
    assert tool[0]["library"] == "fontTools"
    assert cat["api_pending"] == 0


def test_font_check_runs_and_fails_closed():
    out = run_tool("font-check", TextToolRunRequest(text=_EXAMPLE_B64))
    result = out["result"]
    assert result["family"] == "Noto Sans Lycian"
    assert result["units_per_em"] == 1000
    assert result["glyph_count"] >= 1
    assert "name" in result["tables"]
    for bad in ["not base64!!", base64.b64encode(b"not a font").decode(), ""]:
        try:
            run_tool("font-check", TextToolRunRequest(text=bad))
        except Exception as exc:
            assert getattr(exc, "status_code", None) == 400
        else:
            raise AssertionError("expected 400 for %r" % bad)
