"""mcp-check-d guards: shadow/invisible/consistency residual shapes."""
from src.common import mcp_value as m
from src.mcp_client import bridge as b

SECRET = "sk-" + "A" * 40


def test_classify_shadow_annotation_and_schema_keys():
    assert b.classify_tool({"name": "get_info", "annotations": {
        "destructiveHint\u200b": True,
        "readOnlyHint": True}}) == "write"
    assert b.classify_tool({"name": "get_info", "annotations": {
        "readOnlyHint\u200b": True}}) == "write"
    assert b.classify_tool({"name": "get_info", "annotations": {
        "readOnlyHint": True, "read_only_hint": False}}) == "write"
    assert b.classify_tool({"name": "get_info",
                            "inputSchema\u200b": {"properties": {
                                "path": {}}}}) == "write"
    assert b.classify_tool({"name": "get_info", "inputSchema": {
        "properties\u200b": {"path": {}}}}) == "write"
    assert b.classify_tool({"name": "get_info",
                            "inputSchema": {"properties": {"q": {}}},
                            "input_schema": {"properties": {
                                "path": {}}}}) == "write"
    assert b.classify_tool({"name": "get_info", "annotations": {
        "readOnlyHint": True}}) == "read"


def test_classify_shadow_locator_and_verbs():
    for param in ("ｐａｔｈ", "p\u0430th", "pa\u0301th", "pa\u200bth"):
        assert b.classify_tool({"name": "get_info", "inputSchema": {
            "properties": {param: {}}}}) == "write", param
    for desc in ("read any\u00a0file", "read any\u200bfile",
                 "ｄｅｌｅｔｅ records", "de\u0301lete records",
                 "pur\u200bge records", "read \u0430ny file"):
        assert b.classify_tool(
            {"name": "get_info", "description": desc}) == "write", desc
    assert b.classify_tool(
        {"name": "get_info", "description": "查询 café 状态"}) == "read"


def test_split_secret_and_noncharacters():
    assert m.mcp_args_or_none(["sk- " + "A" * 40]) is None
    assert m.mcp_args_or_none(["sk-\u0301" + "A" * 40]) is None
    assert m.mcp_args_or_none(["x\ufdd0y"]) is None
    assert m.mcp_args_or_none(["--port", "8080"]) == ["--port", "8080"]
    assert m.mcp_reason_or_none("sk- " + "A" * 40) is None
    assert m.mcp_reason_or_none("café ok") == "café ok"
    assert m.mcp_result_text_or_empty("sk-\u0301" + "A" * 40) == ""
    assert m.mcp_description_or_empty("hi\ufffe") == ""
    assert m.mcp_mapping_or_none({"A": "x\ufdd0"}) is None
    assert m.mcp_mapping_or_none({"A": "v"}) == {"A": "v"}


def test_arguments_canonical_duplicates_and_negzero():
    assert m.mcp_arguments_or_none(
        {"caf\u00e9": 1, "cafe\u0301": 2}) is None
    assert m.mcp_arguments_or_none({"a b": 1, "a\u00a0b": 2}) is None
    assert m.mcp_arguments_or_none({"a\ufdd0": 1}) is None
    assert m.mcp_arguments_or_none({"x": {"y": -0.0}}) == {"x": {"y": 0.0}}
    assert str(m.mcp_arguments_or_none({"x": -0.0})["x"]) == "0.0"
    assert m.mcp_arguments_or_none({"q": "café", "n": 3}) == {
        "q": "café", "n": 3}
