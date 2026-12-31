from types import SimpleNamespace

from src.common import plugin_value as pv

SECRET = "sk- abcdefghijklmnopqrstuvwx"


def test_shadow_identity_and_substance():
    assert pv.label_or_none("a\u00a0b") == "a b"
    assert pv.label_or_none("a\u3000  b") == "a b"
    assert pv.label_or_none("\u0301") is None
    assert pv.label_or_none("\u200d") is None
    assert pv.label_or_none("!!!") is None
    assert pv.label_or_none("cafe\u0301") == "caf\u00e9"
    assert pv.label_or_none(" " * 600 + "ok") == "ok"
    assert pv.capabilities_or_empty(["a b", "a\u00a0b", "a  b"]) == ["a b"]
    assert pv.permissions_or_empty(["a b"], {"a\u00a0b"}) == ["a b"]
    tools = pv.tools_or_empty([{"name": "a b"}, {"name": "a\u00a0b"}])
    assert [t["name"] for t in tools] == ["a b"]


def test_split_secret_and_noncharacter_text():
    assert pv.label_or_none(SECRET) is None
    assert pv.text_or_empty(SECRET.replace(" ", "\u00a0")) == ""
    assert pv.text_or_empty("a\ufdd0b") == ""
    assert pv.text_or_empty("\u0301") == ""
    assert pv.text_or_empty("family \U0001f468\u200d\U0001f469") != ""


def test_plugin_id_reserved_shadow():
    assert pv.plugin_id_or_none("CON:foo") is None
    assert pv.plugin_id_or_none("COM0") is None
    assert pv.plugin_id_or_none("com\u00b9.txt") is None
    assert pv.plugin_id_or_none(":foo") is None
    assert pv.plugin_id_or_none("foo:") is None
    assert pv.plugin_id_or_none("memory:p:1.0.0") == "memory:p:1.0.0"


def test_evil_keys_and_plan_exact_shape():
    class Evil(str):
        def __eq__(self, other):
            raise RuntimeError("hook")
        def __hash__(self):
            return hash("name")
    assert pv.tools_or_empty([{Evil("name"): "x"}]) == []
    plan = {"visible_indices": [0], "total": 1, "active": 1,
            "hidden": 0, "extra": 1}
    assert pv.plugin_list_plan_or_none(plan, 1) is None
    del plan["extra"]
    assert pv.plugin_list_plan_or_none(plan, 1)["total"] == 1
    ref = {"entry_id": "e1", "field": "k", "inject_as": "Token"}
    ref2 = {"entry_id": "e1", "field": "k2", "inject_as": "token"}
    assert pv.vault_ref_or_none([ref, ref2]) is None


def test_scope_activation_translate_consistency():
    assert pv.scope_or_none("L1\u200b") == "L1"
    ok = SimpleNamespace(plugin_id="cafe\u0301", status="active\u200b")
    assert pv.activation_result_ok(ok, "caf\u00e9") is True
    tr = SimpleNamespace(
        source_text="hello", translated_text=SECRET,
        source_language="en", target_language="zh",
        confidence=-0.0, from_cache=False)
    assert pv.translate_result_or_none(tr) is None
    tr.translated_text = "bonjour"
    out = pv.translate_result_or_none(tr)
    assert out["confidence"] == 0.0
    assert str(out["confidence"]) == "0.0"
