"""Plugin residual guards (plugin-check-f 20261227)."""
from types import SimpleNamespace

from src.common.plugin_value import (
    capabilities_or_empty, label_or_none, module_path_or_none,
    permissions_or_empty, plugin_id_or_none, text_or_empty,
    tools_or_empty, translate_result_or_none, vault_ref_or_none,
)


def test_invisible_shadow_identities_refused_zwj_kept():
    assert label_or_none("admin\u2028x") is None
    assert label_or_none("admin\u2029x") is None
    assert label_or_none("admin\u034f") is None
    assert label_or_none("admin\ufe0f") is None
    assert label_or_none("admin\U000e0100") is None
    assert label_or_none("a\u200db") == "a\u200db"
    assert label_or_none("a\u200cb") == "a\u200cb"
    assert tools_or_empty([{"name": "read"}, {"name": "read\u034f"}]) == [
        {"name": "read", "description": ""}]


def test_plugin_id_and_module_path_shapes():
    assert plugin_id_or_none("%2e%2e%2fetc") is None
    assert plugin_id_or_none("a|b") is None
    assert plugin_id_or_none("memory:p:1.0.0") == "memory:p:1.0.0"
    assert plugin_id_or_none("CON") is None
    assert plugin_id_or_none("con.txt") is None
    assert plugin_id_or_none("plugin.") is None
    assert plugin_id_or_none("my-plugin_1") == "my-plugin_1"
    assert module_path_or_none("src.123abc") is None
    assert module_path_or_none("src.-bad") is None
    assert module_path_or_none("src.class") is None
    assert module_path_or_none("src.my_plugin") == "src.my_plugin"
    assert module_path_or_none("src.my-plugin") == "src.my-plugin"


def test_garbage_caps_and_text_surface():
    assert label_or_none("x", "y") == "x"
    assert label_or_none("x" * 5000, 10 ** 9) is None
    assert text_or_empty("x", "y") == "x"
    assert text_or_empty("a\x1b[31mred") == ""
    assert text_or_empty("a\u2028b") == ""
    assert text_or_empty("line1\nline2") == "line1\nline2"
    assert len(text_or_empty(" " * 5000000 + "x")) <= 2000


def test_bounded_read_scans():
    assert len(capabilities_or_empty(
        {f"c{i}" for i in range(200000)})) <= 128
    assert permissions_or_empty(
        ["read"], {f"x{i}" for i in range(200000)}) == []
    assert permissions_or_empty(["read"], ["read", "write"]) == ["read"]


def test_vault_ref_shapes():
    assert vault_ref_or_none(
        {"entry_id": "../../etc", "field": "f",
         "inject_as": "password"}) is None
    assert vault_ref_or_none(
        {"entry_id": "e1", "field": "f",
         "inject_as": "PATH=/tmp"}) is None
    assert vault_ref_or_none(
        {"entry_id": "e1", "field": "f", "inject_as": "A B"}) is None
    assert vault_ref_or_none(
        {"entry_id": "e1", "field": "9bad",
         "inject_as": "password"}) is None
    assert vault_ref_or_none([
        {"entry_id": "e1", "field": "username", "inject_as": "username"},
        {"entry_id": "e1", "field": "password", "inject_as": "username"},
    ]) is None
    assert vault_ref_or_none(
        {"entry_id": "e1", "field": "password",
         "inject_as": "password"}) == {
        "entry_id": "e1", "field": "password", "inject_as": "password"}


def _translate(**kw):
    base = dict(source_text="hello", translated_text="你好",
                source_language="en", target_language="zh-CN",
                confidence=0.5, from_cache=False)
    base.update(kw)
    return translate_result_or_none(SimpleNamespace(**base))


def test_translate_result_shapes():
    assert _translate(confidence=10 ** 400) is None
    assert _translate(source_text="") is None
    assert _translate(translated_text="") is None
    assert _translate(translated_text="\u202eevil") is None
    assert _translate(source_language="!!") is None
    assert _translate(target_language="??") is None
    good = _translate()
    assert good["translated_text"] == "你好"
    assert good["confidence"] == 0.5
