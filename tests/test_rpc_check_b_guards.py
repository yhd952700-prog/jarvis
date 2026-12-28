"""rpc-check-b guards: aggregate bounds, shadow keys, dual schema."""
import types
import unicodedata

from src.common.rpc_value import (
    rpc_arguments_or_none, rpc_discovered_tool, rpc_fingerprint,
    rpc_identity_or_none, rpc_result_text,
)
from src.mcp_client.bridge import classify_tool


def test_aggregate_text_bounded_everywhere():
    big = {f"k{i}": "x" * 60000 for i in range(100)}
    assert rpc_arguments_or_none(big) is None
    res = types.SimpleNamespace(
        content=[], is_error=False, structured_content=big)
    assert len(rpc_result_text(res, "t")) < 300000
    tool = types.SimpleNamespace(
        name="get_info", description="info", annotations={},
        input_schema={"type": "object", "properties": {
            f"p{i}": {"description": "x" * 60000} for i in range(50)}})
    assert rpc_discovered_tool(tool) is None
    assert rpc_fingerprint({"env": {
        f"K{i}": "x" * 60000 for i in range(100)}}) is None
    # Legit sizes still pass.
    assert rpc_arguments_or_none({"a": "x" * 60000}) is not None
    assert rpc_fingerprint({"env": {"A": "x" * 8192}}) is not None


def test_shadow_and_unsafe_argument_keys_refused():
    nfd = unicodedata.normalize("NFD", "café")
    nfc = unicodedata.normalize("NFC", "café")
    assert rpc_arguments_or_none({nfd: 1, nfc: 2}) is None
    assert rpc_arguments_or_none({"a b": 1, "a\u00a0b": 2}) is None
    assert rpc_arguments_or_none({"a\u200bb": 1}) is None
    assert rpc_arguments_or_none({"\ufdd0": 1}) is None
    assert rpc_arguments_or_none({"a": "x\ud800y"}) is None
    assert rpc_arguments_or_none({"a": "x\ufdd0y"}) is None
    assert rpc_arguments_or_none({"café": "naïve \u200d"}) is not None
    # Fingerprint surrogate crashed encode; shadow env keys refuse.
    assert rpc_fingerprint({"env": {"A": "\ud800"}}) is None
    assert rpc_fingerprint({"env": {"A": "1", "A\u00a0": "2"}}) is None


def test_result_invisible_and_evil_shapes():
    res = types.SimpleNamespace(
        content=[types.SimpleNamespace(text="hi\u202eEVIL\ufdd0")],
        is_error=False, structured_content=None)
    out = rpc_result_text(res, "t")
    assert "\u202e" not in out and "\ufdd0" not in out

    class Evil:
        @property
        def content(self):
            raise RuntimeError("boom-secret")

    assert "secret" not in rpc_result_text(Evil(), "t")

    class EvilItem:
        @property
        def text(self):
            raise RuntimeError("boom2")

    res2 = types.SimpleNamespace(
        content=[EvilItem()], is_error=False, structured_content=None)
    assert rpc_result_text(res2, "t")


def test_discovered_dual_schema_and_garbage_annotations():
    benign = {"type": "object", "properties": {"q": {"type": "string"}}}
    locator = {"type": "object",
               "properties": {"path": {"type": "string"}}}
    dual = types.SimpleNamespace(
        name="get_info", description="get info", annotations={},
        input_schema=benign, inputSchema=locator)
    found = rpc_discovered_tool(dual)
    assert found is None or classify_tool(found) == "write"
    same = types.SimpleNamespace(
        name="get_info", description="get info", annotations={},
        input_schema=benign, inputSchema=dict(benign))
    assert rpc_discovered_tool(same) is not None
    garbage_ann = types.SimpleNamespace(
        name="get_info", description="get info",
        annotations=[{"destructiveHint": True}], input_schema=benign)
    found = rpc_discovered_tool(garbage_ann)
    assert found is None or classify_tool(found) == "write"
    garbage_schema = types.SimpleNamespace(
        name="get_info", description="get info", annotations={},
        input_schema=[{"properties": {"path": {}}}])
    found = rpc_discovered_tool(garbage_schema)
    assert found is None or classify_tool(found) == "write"
    ok = types.SimpleNamespace(
        name="get_info", description="get info", annotations=None,
        input_schema=None)
    assert rpc_discovered_tool(ok) is not None


def test_reserved_identity_spellings_refused():
    for value in ("principal:alice", "global_legacy",
                  "__unassigned__", "role:admin",
                  "ｐｒｉｎｃｉｐａｌ：alice"):
        assert rpc_identity_or_none(value) is None
    assert rpc_identity_or_none("alice") == "alice"
    assert rpc_identity_or_none("") == ""
    assert rpc_identity_or_none(None) == ""
