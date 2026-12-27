"""报表生成薄切片（数据组候选入列 2026-12-23）。

审计结论（140cov-B B18）：Evidence MIT=E 外部 POC 维持、
Typst Apache-2.0 / WeasyPrint BSD-3=B 级 PDF 子件候选，
均未嵌入；duckdb 只读分析（src/common/analytics_query）
是报表聚合唯一权威不重造。真缺口是把调用方已按权限过滤
的行渲染成可交付报表：本模块做 Markdown/CSV/HTML 表格
+ 数值列汇总，口径定义留调用方，数据只读不落第二账本。

安全：CSV 公式注入（= + - @ 开头）单引号转义；HTML 全
转义；行列上限 fail-closed；必带 space_id。

判定唯一权威是 TS 核心
``sidecar/src/data-report-judgement.ts``
（双引擎 217A 真移植，判定形态 Paperclip MIT
validators，IPC ``data.report``）：space 门、fmt
白名单、columns/rows 形状与上限门、逐行 dict 与
未知列门、标题回退判定、数值列汇总选取与聚合、
CSV 公式注入转义判定。此前 Python 判定已删，本
模块只做分阶段探针适配保旧序短路：space、fmt、
columns、rows、逐行、title、渲染单元格、summary。
typed facts 进 IPC（探针结果、格式/单元格类别、
数值事实），space/title/列名/行文本原文不进
IPC，值与错误文案本地回填，Markdown/CSV/HTML
渲染留 Python 数据面。信封为调用方真 Space；
无效 Space 主张走 global_legacy 信封由 TS 核心
裁定旧错误。核心不可用上抛 fail-closed，绝不
本地编造判定。冷路径（gateway/data_api 报表
端点）。

怪癖保：行列上限归 TS（columns 50 / rows
5000）；未知列只在有行时判定（空行集不查）；
空标题回退本地默认标签；汇总列须每行数值
（bool/文本/缺失单元格都破坏）；聚合保 Python
float 语义（行序求和、NaN 污染 sum/avg 且按
比较序占 min/max、巨大 int 转 float 溢出）；
CSV 渲染文本以 = + - @ tab CR 开头者加单引号
前缀（负数单元格同样转义）；探针错误只在旧
判定抛出处按旧序抛。
"""
from __future__ import annotations

import csv
import html
import io
import math
from typing import Any


class ReportError(ValueError):
    """报表非法请求（fail-closed）。"""


def _judge(envelope: str, params: dict[str, Any],
           errors: dict[str, BaseException]) -> dict[str, Any]:
    from src.dual_engine.data_report_judgement import judge

    verdict = judge("render_report", envelope, params)
    if verdict.get("action") == "raise":
        source = str(verdict.get("source"))
        if source in errors:
            raise errors[source]
        raise TypeError(
            f"data report probe {source} failed "
            "without a captured error")
    return verdict


def _space_gate(space_id: Any) -> tuple[str, Any]:
    """Probe the legacy space coercion in order;
    the TS core decides the refusal. An invalid
    claim travels under global_legacy."""
    from src.dual_engine.data_report_judgement import GLOBAL_SPACE

    errors: dict[str, BaseException] = {}
    space: Any = ""
    kind = "blank"
    try:
        space = str(space_id or "").strip()
        kind = "ok" if space else "blank"
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["space_probe"] = exc
    envelope = (str.__str__(space)
                if kind == "ok" and isinstance(space, str)
                else GLOBAL_SPACE)
    verdict = _judge(
        envelope,
        {"phase": "space", "space_kind": kind,
         "error_source": "space_probe" if errors else None},
        errors)
    if verdict.get("action") == "refuse_space":
        raise ReportError(
            "必须带 space_id（Space 隔离，fail-closed）")
    return envelope, space


def _fmt_gate(envelope: str, fmt: Any) -> str:
    """Probe legacy whitelist membership in order;
    the TS core owns the whitelist verdict and the
    render-format selection."""
    errors: dict[str, BaseException] = {}
    member = False
    fmt_class = "other"
    try:
        member = fmt in ("markdown", "csv", "html")
        if isinstance(fmt, str) \
                and str.__str__(fmt) in ("markdown", "csv", "html"):
            fmt_class = str.__str__(fmt)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["fmt_probe"] = exc
    verdict = _judge(
        envelope,
        {"phase": "fmt", "member": bool(member),
         "fmt_class": fmt_class,
         "error_source": "fmt_probe" if errors else None},
        errors)
    if verdict.get("action") == "refuse_fmt":
        raise ReportError(
            f"不支持的报表格式: {fmt!r}（PDF 待 Typst/"
            "WeasyPrint 子件触发，不假做）")
    return str(verdict.get("fmt_class"))


def _columns_gate(envelope: str, columns: Any) -> None:
    """Probe legacy truthiness then length, in
    or-chain order; the TS core owns the cap."""
    errors: dict[str, BaseException] = {}
    truthy = False
    length = None
    try:
        truthy = bool(columns)
        if truthy:
            length = len(columns)
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["columns_probe"] = exc
    verdict = _judge(
        envelope,
        {"phase": "columns_shape", "truthy": truthy,
         "length": length,
         "error_source": "columns_probe" if errors else None},
        errors)
    if verdict.get("action") == "refuse_columns":
        raise ReportError("columns 不能为空且不超过上限")


def _rows_gate(envelope: str, rows: Any) -> None:
    """Probe legacy list shape then length, in
    or-chain order; the TS core owns the cap."""
    errors: dict[str, BaseException] = {}
    is_list = isinstance(rows, list)
    length = None
    if is_list:
        try:
            length = len(rows)
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["rows_probe"] = exc
    verdict = _judge(
        envelope,
        {"phase": "rows_shape", "is_list": is_list,
         "length": length,
         "error_source": "rows_probe" if errors else None},
        errors)
    if verdict.get("action") == "refuse_rows":
        raise ReportError("rows 须为列表且不超过上限")


def _row_gate(envelope: str, row: Any, columns: Any) -> None:
    """Probe legacy per-row dict shape, then the
    unknown-column set difference; the TS core
    decides both refusals. Column names stay
    local; only the unknown count crosses IPC."""
    errors: dict[str, BaseException] = {}
    is_dict = isinstance(row, dict)
    unknown: Any = None
    unknown_count = None
    if is_dict:
        try:
            unknown = set(columns) - set(row)
            unknown_count = len(unknown)
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["row_probe"] = exc
    verdict = _judge(
        envelope,
        {"phase": "row", "is_dict": is_dict,
         "unknown_count": unknown_count,
         "error_source": "row_probe" if errors else None},
        errors)
    if verdict.get("action") == "refuse_row_dict":
        raise ReportError("rows 每行须为 dict")
    if verdict.get("action") == "refuse_unknown":
        raise ReportError(f"列不存在于数据行: {sorted(unknown)}")


def _title_gate(envelope: str, title: Any) -> str:
    """Probe the legacy title coercion in order;
    the TS core selects the local default label
    for a blank title."""
    errors: dict[str, BaseException] = {}
    text: Any = ""
    try:
        text = str(title or "").strip()
    except BaseException as exc:  # noqa: BLE001 - TS selects
        errors["title_probe"] = exc
    verdict = _judge(
        envelope,
        {"phase": "title", "empty": not text,
         "error_source": "title_probe" if errors else None},
        errors)
    if verdict.get("action") == "use_default_title":
        return "报表"
    return text


def _cell(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, str):
        return str.__str__(value)
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, (dict, list, tuple)):
        # 容器绝不 repr 骑行：敏感键清洗后 JSON 文本。
        import json

        from src.common.export_value import clean_export_value
        return json.dumps(clean_export_value(value),
                          ensure_ascii=False,
                          separators=(", ", ": "))
    isoformat = getattr(value, "isoformat", None)
    if callable(isoformat):
        try:
            return str(isoformat())
        except Exception:
            return ""
    return ""


def _markdown(title: str, rows: list[dict[str, Any]],
              columns: list[str]) -> str:
    def esc(text: str) -> str:
        return text.replace("|", "\\|").replace("\n", " ")

    lines = [f"# {title}", "",
             "| " + " | ".join(esc(c) for c in columns) + " |",
             "| " + " | ".join("---" for _ in columns) + " |"]
    for row in rows:
        lines.append("| " + " | ".join(
            esc(_cell(row.get(c))) for c in columns) + " |")
    return "\n".join(lines) + "\n"


_CSV_CLASSES = {"=": "eq", "+": "plus", "-": "minus",
                "@": "at", "\t": "tab", "\r": "cr"}


def _csv(envelope: str, rows: list[dict[str, Any]],
         columns: list[str]) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    rendered = [[_cell(row.get(col)) for col in columns]
                for row in rows]
    # 表头同为公式面，与单元格同批判定中和。
    header = [_cell(col) for col in columns]
    classes = [_CSV_CLASSES.get(text[:1], "other" if text else "empty")
               for cells in [header, *rendered] for text in cells]
    verdict = _judge(
        envelope,
        {"phase": "csv_cells", "classes": classes,
         "error_source": None},
        {})
    prefixes = iter(verdict.get("prefixes") or [])
    writer.writerow(
        [("'" + text) if next(prefixes) else text
         for text in header])
    for cells in rendered:
        writer.writerow(
            [("'" + text) if next(prefixes) else text
             for text in cells])
    return buf.getvalue()


def _html(title: str, rows: list[dict[str, Any]],
          columns: list[str]) -> str:
    head = "".join(f"<th>{html.escape(c)}</th>" for c in columns)
    body = "".join(
        "<tr>" + "".join(
            f"<td>{html.escape(_cell(row.get(c)))}</td>"
            for c in columns) + "</tr>"
        for row in rows)
    return (f"<h1>{html.escape(title)}</h1>"
            f"<table><thead><tr>{head}</tr></thead>"
            f"<tbody>{body}</tbody></table>")


def _num_fact(value: Any) -> dict[str, Any]:
    """Typed numeric fact for a summary cell;
    non-numeric cells travel by kind name only."""
    if isinstance(value, bool):
        return {"kind": "bool", "value": 1 if value else 0,
                "special": None}
    if isinstance(value, int):
        return {"kind": "int", "value": str(int.__int__(value)),
                "special": None}
    if isinstance(value, float):
        number = float.__float__(value)
        if math.isnan(number):
            return {"kind": "float", "value": None, "special": "nan"}
        if math.isinf(number):
            return {"kind": "float", "value": None,
                    "special": "inf" if number > 0 else "-inf"}
        return {"kind": "float", "value": number, "special": None}
    return {"kind": "other", "value": None, "special": None}


def _float_value(fact: dict[str, Any]) -> float:
    if fact["special"] == "nan":
        return float("nan")
    if fact["special"] == "inf":
        return float("inf")
    if fact["special"] == "-inf":
        return float("-inf")
    if fact["special"] == "negzero":
        return -0.0
    return float(fact["value"])


def _summary(envelope: str, rows: list[dict[str, Any]],
             columns: list[str]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for col in columns:
        errors: dict[str, BaseException] = {}
        cells: list[dict[str, Any]] = []
        try:
            cells = [_num_fact(row.get(col)) for row in rows]
        except BaseException as exc:  # noqa: BLE001 - TS selects
            errors["summary_probe"] = exc
        verdict = _judge(
            envelope,
            {"phase": "summary_column", "row_count": len(rows),
             "cells": cells,
             "error_source": "summary_probe" if errors else None},
            errors)
        if verdict.get("action") == "raise_overflow":
            raise OverflowError(
                "int too large to convert to float")
        if verdict.get("action") == "summary":
            agg = verdict["summary"]
            out[col] = {
                "count": agg["count"],
                "sum": _float_value(agg["sum"]),
                "avg": _float_value(agg["avg"]),
                "min": _float_value(agg["min"]),
                "max": _float_value(agg["max"]),
            }
    return out


def render_report(*, space_id: str, title: str,
                  rows: list[dict[str, Any]],
                  columns: list[str],
                  fmt: str = "markdown") -> dict[str, Any]:
    """渲染报表；rows 须为调用方已按 Space/权限过滤的行。"""
    envelope, space = _space_gate(space_id)
    fmt_class = _fmt_gate(envelope, fmt)
    _columns_gate(envelope, columns)
    _rows_gate(envelope, rows)
    for row in rows:
        _row_gate(envelope, row, columns)
    label = _title_gate(envelope, title)
    if fmt_class == "markdown":
        content = _markdown(label, rows, columns)
    elif fmt_class == "csv":
        content = _csv(envelope, rows, columns)
    elif fmt_class == "html":
        content = _html(label, rows, columns)
    else:
        # Membership was claimed by equality only;
        # the legacy render lookup raises here.
        content = {"markdown": _markdown,
                   "csv": lambda t, r, c: _csv(envelope, r, c),
                   "html": _html}[fmt](label, rows, columns)
    return {
        "space_id": space, "title": label, "format": fmt,
        "row_count": len(rows), "columns": list(columns),
        "summary": _summary(envelope, rows, columns),
        "content": content,
    }
