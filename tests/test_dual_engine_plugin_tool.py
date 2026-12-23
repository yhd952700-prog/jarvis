"""Plugin-tool judgement sole authority is the TS core
(dual198 A): the seven plugin utility wrappers judge
through sidecar/src/plugin-tool-judgement.ts via the
resident test transport injected in conftest; text,
title, unit and timezone strings never cross IPC and a
core outage fails closed.
"""
from __future__ import annotations

import pytest

import src.ai.tools.plugin_tools as plugin_tools
import src.dual_engine.plugin_tool_judgement as contract


class FakePlugin:
    def encode(self, body, variant=None):
        return {"op": "encode", "body": body, "variant": variant}

    def decode(self, body, variant=None):
        return {"op": "decode", "body": body, "variant": variant}

    def hash(self, body, algorithm=None):
        return {"body": body, "algorithm": algorithm}

    def convert(self, number, src, dst):
        return {"number": number, "src": src, "dst": dst}

    def get_current_time(self, tz):
        return {"tz": tz}

    def generate(self, *args, **kw):
        if "version" in kw:
            if kw["version"] == 1:
                raise RuntimeError("no mac")
            return f"uuid-v{kw['version']}"
        return {"body": args[0], **kw}

    def to_roman(self, number):
        return {"roman": number}

    def from_roman(self, body):
        return {"value": body}


@pytest.fixture(autouse=True)
def fake_plugin(monkeypatch):
    monkeypatch.setattr(
        plugin_tools, "_plugin", lambda name, path: FakePlugin())


def test_base64_and_hash_gates():
    assert '"encode"' in plugin_tools.base64_text(
        "", operation=" ENCODE ", data="abc")
    assert '"decode"' in plugin_tools.base64_text(
        "abc", operation="decode")
    assert plugin_tools.base64_text(
        "abc", operation="zip") == "operation 只能是 encode 或 decode。"
    assert '"sha256"' in plugin_tools.hash_text("abc", algorithm="")
    assert plugin_tools.hash_text(
        "abc", algorithm="sha3") == \
        "algorithm 只能是 md5 / sha1 / sha256 / sha512。"


def test_convert_and_timezone_gates():
    assert plugin_tools.convert_units(1, from_unit="km") == \
        "请提供 from_unit 与 to_unit 参数（如 km → mi）。"
    assert plugin_tools.convert_units(
        "x", from_unit="km", to_unit="mi") == "value 必须是数字。"
    assert '"number": 1.5' in plugin_tools.convert_units(
        "1.5", **{"from": "km", "to": "mi"})
    assert '"Asia/Shanghai"' in plugin_tools.timezone_time(
        operation="now", to_tz="")
    assert plugin_tools.timezone_time() == \
        "请提供 time_str 参数（如 '2026-11-12 12:00:00'）。"
    assert '"UTC"' in plugin_tools.timezone_time(
        "2026-11-12 12:00:00", from_tz="")


def test_uuid_roman_slug_gates():
    assert plugin_tools.generate_uuid("4") == "uuid-v4"
    assert plugin_tools.generate_uuid(2) == \
        "version 只能是 1 / 3 / 4 / 5 / 7。"
    assert plugin_tools.generate_uuid("x") == \
        "version 只能是 1 / 3 / 4 / 5 / 7。"
    assert plugin_tools.generate_uuid(1) == "生成 UUID 失败：no mac"
    assert '"roman": 2024' in plugin_tools.roman_numeral("2024")
    assert '"value": "MMXXIV"' in plugin_tools.roman_numeral(
        operation="from_roman", roman=" MMXXIV ")
    assert plugin_tools.roman_numeral(operation="from_roman") == \
        "请提供 value 参数（罗马数字，如 'MMXXIV'）。"
    assert plugin_tools.roman_numeral("x") == \
        "value 必须是 1–3999 的整数。"
    assert plugin_tools.make_slug("  ") == \
        "请提供 text 参数（要转 slug 的标题）。"
    assert plugin_tools.make_slug("Hi", max_length="x") == \
        "max_length 必须是整数。"
    assert '"max_length": 12' in plugin_tools.make_slug(
        "", title=" Hi ", max_length="12")


def test_core_unavailable_fails_closed(monkeypatch):
    def down(*args, **kw):
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", down)
    with pytest.raises(contract.SidecarUnavailableError):
        plugin_tools.base64_text("abc")
