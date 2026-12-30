"""patrol-entry-wiring13: tomlkit toml-edit daily entry guard."""
from src.gateway.text_tools_api import (
    TextToolRunRequest,
    get_catalog,
    run_tool,
)


def test_toml_edit_in_catalog_connected():
    cat = get_catalog()
    tool = [t for t in cat["tools"] if t["id"] == "toml-edit"]
    assert len(tool) == 1
    assert tool[0]["api_connected"] and tool[0]["frontend_connected"]
    assert tool[0]["library"] == "tomlkit"
    assert cat["api_pending"] == 0


def test_toml_edit_runs_and_fails_closed():
    out = run_tool(
        "toml-edit",
        TextToolRunRequest(
            text='# 名字\nname = "old" # 行尾\n[server]\nport = 8000\n',
            options={"keys": ["server", "port"], "value": 9000},
        ),
    )
    result = out["result"]
    assert "# 名字" in result["toml"]
    assert 'name = "old" # 行尾' in result["toml"]
    assert "port = 9000" in result["toml"]
    bad = [
        ("", {"keys": ["a"], "value": 1}),
        ("a = ", {"keys": ["a"], "value": 1}),
        ("a = 1\na = 2\n", {"keys": ["a"], "value": 3}),
        ("a = 1\n", {"keys": ["missing", "b"], "value": 3}),
        ("a = 1\n", {"keys": [], "value": 3}),
        ("a = 1\n", {"keys": ["a"], "value": None}),
        ("a = 1\n", {"keys": ["a"]}),
        ("a = 1\n", {"keys": ["a"], "value": 3, "bogus": 1}),
    ]
    for text, options in bad:
        try:
            run_tool("toml-edit",
                     TextToolRunRequest(text=text, options=options))
        except Exception as exc:
            assert getattr(exc, "status_code", None) == 400, (text, options)
        else:
            raise AssertionError(f"bad input accepted: {text!r} {options!r}")
    from src.common.toml_edit import edit_toml_value

    assert edit_toml_value("a = 1\n" + "#x\n" * 40000, ["a"], 3) is None
