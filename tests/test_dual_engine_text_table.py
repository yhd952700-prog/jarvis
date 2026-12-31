"""Dual-engine 231A: text table judgement TS sole authority."""
from __future__ import annotations

import pytest

from src.common.text_table import (
    TextTableError,
    render_record_table,
    render_text_table,
)
from src.dual_engine.text_table_judgement import build_request


def test_contract_shape():
    request = build_request("text_table", "global_legacy",
                            {"phase": "table"})
    assert request["method"] == "text_table"
    assert request["space_id"] == "global_legacy"


def test_render_styles_roundtrip():
    assert render_text_table(
        ["名称", "大小"], [["报告", "1 KB"], ["a", "22 B"]]
    ) == "名称  大小\n----  ----\n报告  1 KB\na     22 B"
    assert render_record_table(
        [{"a": 1, "b": "x"}, {"a": 22, "c": None}]
    ) == "a  | b | c   \n-------------\n1  | x |     \n22 |   | None"
    assert render_record_table([]) == "(empty)"


def test_gates_fail_closed():
    with pytest.raises(TextTableError, match="表头不能为空"):
        render_text_table([], [])
    with pytest.raises(TextTableError, match="未知分隔线样式"):
        render_text_table(["a"], [], rule="bogus")
    with pytest.raises(TextTableError, match="列宽上限非法"):
        render_text_table(["a"], [], max_column_width=0)
    with pytest.raises(TextTableError, match="分隔符非法"):
        render_text_table(["a"], [], separator="\x1b")
    with pytest.raises(TextTableError, match="参差行"):
        render_text_table(["a", "b"], [["only"]])
    with pytest.raises(TextTableError, match="记录不是映射"):
        render_record_table([{"a": 1}, ["not-a-map"]])
    with pytest.raises(TextTableError, match="记录无任何列"):
        render_record_table([{}, {}])


def test_sanitize_and_cap():
    out = render_text_table(
        ["h\x1b[31m"], [["a\tb\nc\x07d"]], max_column_width=3)
    assert "\x1b" not in out
    assert "\x07" not in out
    assert out.splitlines()[1] == "---"


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.text_table_judgement as contract

    def down():
        raise RuntimeError("core down")

    monkeypatch.setattr(contract, "default_client", down)
    with pytest.raises(RuntimeError):
        render_text_table(["a"], [["b"]])
