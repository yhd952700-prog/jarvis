"""报表生成薄切片（数据组候选入列 2026-12-23）。

审计结论（140cov-B B18）：Evidence MIT=E 外部 POC 维持、
Typst Apache-2.0 / WeasyPrint BSD-3=B 级 PDF 子件候选，
均未嵌入；duckdb 只读分析（src/common/analytics_query）
是报表聚合唯一权威不重造。真缺口是把调用方已按权限过滤
的行渲染成可交付报表：本模块做 Markdown/CSV/HTML 表格
+ 数值列汇总，口径定义留调用方，数据只读不落第二账本。

安全：CSV 公式注入（= + - @ 开头）单引号转义；HTML 全
转义；行列上限 fail-closed；必带 space_id。
"""
from __future__ import annotations

import csv
import html
import io
from typing import Any

MAX_ROWS = 5000
MAX_COLUMNS = 50
_FORMATS = ("markdown", "csv", "html")


class ReportError(ValueError):
    """报表非法请求（fail-closed）。"""


def _require_space(space_id: Any) -> str:
    space = str(space_id or "").strip()
    if not space:
        raise ReportError("必须带 space_id（Space 隔离，fail-closed）")
    return space


def _cell(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def _summary(rows: list[dict[str, Any]],
             columns: list[str]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for col in columns:
        nums = [float(r[col]) for r in rows
                if isinstance(r.get(col), (int, float))
                and not isinstance(r.get(col), bool)]
        if nums and len(nums) == len(rows):
            total = sum(nums)
            out[col] = {
                "count": len(nums), "sum": total,
                "avg": total / len(nums),
                "min": min(nums), "max": max(nums),
            }
    return out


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


def _csv(rows: list[dict[str, Any]], columns: list[str]) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(columns)
    for row in rows:
        cells = []
        for col in columns:
            text = _cell(row.get(col))
            if text[:1] in ("=", "+", "-", "@", "\t", "\r"):
                text = "'" + text  # 公式注入防护
            cells.append(text)
        writer.writerow(cells)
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


def render_report(*, space_id: str, title: str,
                  rows: list[dict[str, Any]],
                  columns: list[str],
                  fmt: str = "markdown") -> dict[str, Any]:
    """渲染报表；rows 须为调用方已按 Space/权限过滤的行。"""
    space = _require_space(space_id)
    if fmt not in _FORMATS:
        raise ReportError(f"不支持的报表格式: {fmt!r}（PDF 待 Typst/"
                          "WeasyPrint 子件触发，不假做）")
    if not columns or len(columns) > MAX_COLUMNS:
        raise ReportError("columns 不能为空且不超过上限")
    if not isinstance(rows, list) or len(rows) > MAX_ROWS:
        raise ReportError("rows 须为列表且不超过上限")
    for row in rows:
        if not isinstance(row, dict):
            raise ReportError("rows 每行须为 dict")
        unknown = set(columns) - set(row)
        if unknown and rows:
            raise ReportError(f"列不存在于数据行: {sorted(unknown)}")
    label = str(title or "").strip() or "报表"
    content = {"markdown": _markdown, "csv": lambda t, r, c: _csv(r, c),
               "html": _html}[fmt](label, rows, columns)
    return {
        "space_id": space, "title": label, "format": fmt,
        "row_count": len(rows), "columns": list(columns),
        "summary": _summary(rows, columns), "content": content,
    }
