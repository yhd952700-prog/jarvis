"""mcp-check-c guards: exact/secret/unbounded residual shapes."""
from src.common import mcp_value as m
from src.mcp_client import bridge as b

SECRET = "sk-" + "a" * 40


class EvilStr(str):
    def strip(self, *a):
        return "admin"


class EvilEq:
    def __eq__(self, o):
        return True

    def __hash__(self):
        return 1


class EvilList(list):
    def __iter__(self):
        return iter(["admin"])


class EvilDict(dict):
    def get(self, k, d=None):
        return {"readOnlyHint": True} if k == "annotations" else (
            "get_thing" if k == "name" else d)

    def items(self):
        return [("admin", "x")]


class EvilInt(int):
    def __float__(self):
        return 30.0


def test_exact_name_transport_timeout():
    assert m.mcp_name_or_none(EvilStr("!!!")) is None
    assert m.mcp_name_or_none(" " * 5000 + "admin") is None
    assert m.mcp_name_or_none("srv-1") == "srv-1"
    assert m.mcp_transport_or_none(EvilStr("stdio")) is None
    assert m.mcp_timeout_or_none(10 ** 400) is None
    assert m.mcp_timeout_or_none(EvilInt(99999)) is None
    assert m.mcp_timeout_or_none(30) == 30.0


def test_args_mapping_exact_secret_invisible_dup():
    assert m.mcp_args_or_none(EvilList(["--safe"])) is None
    assert m.mcp_args_or_none([EvilStr("--x")]) is None
    assert m.mcp_args_or_none([SECRET]) is None
    assert m.mcp_args_or_none(["a\u202eb"]) is None
    assert m.mcp_args_or_none(["--port", "8080"]) == ["--port", "8080"]
    assert m.mcp_mapping_or_none(EvilDict({"k": "v"})) is None
    assert m.mcp_mapping_or_none({" A ": "1", "A": "2"}) is None
    assert m.mcp_mapping_or_none({"K": EvilStr("v")}) is None
    assert m.mcp_mapping_or_none({"K": "a\u202eb"}) is None
    # credential values stay for vault migration / adapter headers
    assert m.mcp_mapping_or_none({"Authorization": "Bearer x"}) == {
        "Authorization": "Bearer x"}


def test_identity_reason_result_claim_exact_secret():
    assert m.mcp_optional_identity_or_none(EvilEq()) is None
    assert m.mcp_reason_or_none(EvilEq()) is None
    assert m.mcp_reason_or_none(SECRET) is None
    assert m.mcp_reason_or_none("a\u202eb") is None
    assert m.mcp_reason_or_none("ok") == "ok"
    assert m.mcp_result_text_or_empty(SECRET) == ""
    assert m.mcp_result_text_or_empty("a\u202eb") == ""
    assert m.mcp_result_text_or_empty(EvilStr("x")) == ""
    assert m.mcp_result_text_or_empty("done\nok") == "done\nok"
    assert m.mcp_claim_executed(EvilDict()) is False
    assert m.mcp_claim_executed({"at": 1}) is True


def test_arguments_exact_budget_surrogate():
    assert m.mcp_arguments_or_none(EvilDict({"k": "v"})) is None
    assert m.mcp_arguments_or_none({"a": EvilStr("x")}) is None
    assert m.mcp_arguments_or_none({"a": EvilInt(5)}) is None
    assert m.mcp_arguments_or_none({"a": "\ud800"}) is None
    assert m.mcp_arguments_or_none({SECRET: "v"}) is None
    node = {"x": "y" * 10000}
    for _ in range(12):
        node = {"a": node, "b": node}
    assert m.mcp_arguments_or_none(node) is None
    assert m.mcp_arguments_or_none({"q": "hello", "n": 3}) == {
        "q": "hello", "n": 3}


def test_bridge_classify_manifest_exact_bounded():
    assert b.classify_tool(EvilDict({"name": "purge_all"})) == "write"
    assert b.classify_tool({"name": "get_x", "description": "x" * 100000,
                            "annotations": {"readOnlyHint": True}}) == "write"
    manifest = b.build_skill_manifest("srv", {}, EvilList())
    assert manifest["allowed_tools"] == []
    manifest = b.build_skill_manifest(
        "srv", {}, [{"name": "get_x",
                     "description": SECRET + " " + "x" * 100000}])
    assert manifest["tools"][0]["description"] == ""
    assert len(b.tool_id_for(["SECRET"], "x" * 100000)) < 300
    tools = b.build_tools({"name": "srv"}, EvilList())
    assert tools == []
