"""rich 终端文本表格唯一权威等价/负测（全球扩展第二十二批分片 B）。

旧面两处手写：artifacts/cli ``_display_width``（east_asian_width 逐码点
计宽）+ ``_pad``/``_render_table``，pipelines/sinks
``ConsoleSink._print_table``（``len``/``ljust``/切片截断）。探针实测旧缺陷：
参差行 IndexError 崩溃、组合字与 ZWJ 家族 emoji 宽度误计、ESC/控制字符
直通终端（文件名可注入终端序列）、CJK 按 len 计宽致列错位且分隔线偏短、
50 字切片劈开组合序列、后行新增键静默丢弃、超长表头不截断与行宽不一致。

新单出口 ``src.common.text_table``：单元格显示宽度/截断/填充归 rich
（MIT，锁 15.0.0，此前 used:no/src 零 import），外壳只做产品契约
（参差行/空表头 fail-closed、控制字符与双向控制符净化、列宽上限、
两种既有版式：双空格分隔+逐列分隔线 / ``" | "`` 分隔+整行分隔线）。
"""

from __future__ import annotations

import io

import pytest

from src.common.text_table import (
    TextTableError,
    render_record_table,
    render_text_table,
)


# ---------------------------------------------------------------------------
# 等价：既有版式逐字保持（普通 ASCII/CJK 旧输出为基准）
# ---------------------------------------------------------------------------

def test_artifacts_style_ascii_cjk_equivalence() -> None:
    assert render_text_table(
        ["名称", "大小"], [["报告", "1 KB"], ["a", "22 B"]]
    ) == "名称  大小\n----  ----\n报告  1 KB\na     22 B"


def test_artifacts_style_no_rows_and_last_column_padded() -> None:
    assert render_text_table(["a"], []) == "a\n-"
    # 旧面末列同样填充到列宽（表头「值」宽 2，单元格「1」补一空格）
    assert render_text_table(["名称", "值"], [["x", "1"]]) == (
        "名称  值\n----  --\nx     1 "
    )


def test_sinks_style_equivalence() -> None:
    assert render_record_table(
        [{"名称": "报告", "n": 1}, {"名称": "a", "n": 22}]
    ) == "名称 | n \n---------\n报告 | 1 \na    | 22"


def test_sinks_style_empty_records() -> None:
    assert render_record_table([]) == "(empty)"


def test_cell_values_coerced_like_old_sinks() -> None:
    assert render_record_table([{"a": None, "b": True}]) == (
        "a    | b   \n-----------\nNone | True"
    )


# ---------------------------------------------------------------------------
# 治愈：宽度归 rich（组合字/ZWJ/旗帜/半角假名）
# ---------------------------------------------------------------------------

def test_combining_and_zwj_widths_align() -> None:
    out = render_text_table(
        ["名称", "值"],
        [["e\u0301clair", "1"], ["\U0001f468\u200d\U0001f469\u200d\U0001f467", "2"]],
    )
    lines = out.split("\n")
    # 列宽 = max(表头 4, e+组合符+clair 显示宽 6, 家族 emoji 显示宽 2) = 6
    assert lines[0] == "名称    值"
    assert lines[2] == "e\u0301clair  1 "
    assert lines[3].endswith("  2 ")
    assert lines[3].startswith("\U0001f468\u200d\U0001f469\u200d\U0001f467    ")


def test_flag_and_halfwidth_widths() -> None:
    out = render_text_table(["x", "y"], [["\U0001f1e8\U0001f1f3", "1"], ["ｱ", "2"]])
    lines = out.split("\n")
    assert lines[2] == "\U0001f1e8\U0001f1f3  1"
    assert lines[3] == "ｱ   2"


def test_max_column_width_truncates_by_cells_not_codepoints() -> None:
    # 旧 sinks 切片 [:50] 把 60 个汉字原样放行（显示宽 120）；
    # 新面按显示单元格截到 50（25 个汉字），组合序列不被劈开。
    out = render_record_table([{"x": "中" * 60}])
    lines = out.split("\n")
    assert lines[2] == "中" * 25
    out2 = render_record_table([{"x": "e\u0301" * 60}])
    assert out2.split("\n")[2] == "e\u0301" * 50


def test_long_header_truncated_to_same_cap() -> None:
    out = render_record_table([{"h" * 60: "v" * 70}])
    lines = out.split("\n")
    assert lines[0] == "h" * 50
    assert lines[1] == "-" * 50
    assert lines[2] == "v" * 50


def test_later_record_new_keys_not_dropped() -> None:
    out = render_record_table([{"a": 1}, {"a": 2, "extra": "丢"}])
    assert out == "a | extra\n---------\n1 |      \n2 | 丢   "


# ---------------------------------------------------------------------------
# 负测：fail-closed / 净化
# ---------------------------------------------------------------------------

def test_ragged_rows_rejected_not_index_error() -> None:
    with pytest.raises(TextTableError):
        render_text_table(["a", "b"], [["x"]])
    with pytest.raises(TextTableError):
        render_text_table(["a"], [["x", "y"]])


def test_empty_headers_rejected() -> None:
    with pytest.raises(TextTableError):
        render_text_table([], [])
    with pytest.raises(TextTableError):
        render_record_table([{}])


def test_invalid_options_rejected() -> None:
    with pytest.raises(TextTableError):
        render_text_table(["a"], [], separator="\x1b[31m")
    with pytest.raises(TextTableError):
        render_text_table(["a"], [], max_column_width=0)
    with pytest.raises(TextTableError):
        render_text_table(["a"], [], rule="bogus")  # type: ignore[arg-type]


def test_terminal_injection_sanitized() -> None:
    out = render_text_table(
        ["名称", "值"],
        [["\x1b[31mred\x1b[0m", "3"], ["a\tb\nc\rd", "4"], ["x\u202ey", "5"]],
    )
    assert "\x1b" not in out
    assert "\t" not in out and "\r" not in out
    # 换行只作行分隔：表头+分隔线+3 行恰好 5 行，单元格内换行变空格
    lines = out.split("\n")
    assert len(lines) == 5
    assert "a b c d" in lines[3]
    assert "\u202e" not in out


def test_markup_like_text_stays_literal() -> None:
    out = render_text_table(["a"], [["[bold]markup[/bold]"]])
    assert "[bold]markup[/bold]" in out


# ---------------------------------------------------------------------------
# 调用方接线：旧手写实现已删、两处走单出口
# ---------------------------------------------------------------------------

def test_callers_use_single_exit_and_old_handwritten_gone() -> None:
    import pathlib

    root = pathlib.Path(__file__).resolve().parents[1]
    cli = (root / "src/artifacts/cli.py").read_text(encoding="utf-8")
    sinks = (root / "src/pipelines/sinks.py").read_text(encoding="utf-8")
    assert "east_asian_width" not in cli
    assert "_display_width" not in cli and "_pad(" not in cli
    assert "render_text_table" in cli
    assert "ljust" not in sinks
    assert "render_record_table" in sinks


def test_console_sink_table_end_to_end() -> None:
    from src.pipelines.sinks import ConsoleSink

    sink = ConsoleSink(output_format="table")
    sink._stream = io.StringIO()
    sink._is_open = True
    sink._print_table([{"名称": "报告", "n": 1}, {"名称": "a", "n": 22, "extra": "丢"}])
    out = sink._stream.getvalue()
    assert "extra" in out and "丢" in out
    assert "\x1b" not in out
