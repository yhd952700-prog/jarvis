"""LaTeX document summary single exit, backed by pylatexenc.

pylatexenc 2.12 (MIT, already declared; see
``src/documents/tex_job.py``) is the sole LaTeX parsing authority;
this module only exposes that parse as a daily entry
(patrol-entry-wiring27): paste .tex, learn its section/subsection/
figure/table/equation/citation counts and title/author presence.
Only counts return -- titles, authors, headings, citation keys and
body text never echo. No documentclass/document, non-str or
oversized -> None.
"""
from __future__ import annotations

from typing import Any, Optional

__all__ = ["summarize_tex"]

MAX_CHARS = 1_000_000


def summarize_tex(value: object) -> Optional[dict[str, Any]]:
    """Structure counts of pasted LaTeX, or None."""
    if not isinstance(value, str) or not value.strip():
        return None
    if len(value) > MAX_CHARS:
        return None
    from pylatexenc.latexwalker import (
        LatexEnvironmentNode,
        LatexMacroNode,
        LatexWalker,
    )

    try:
        nodes, _pos, _len = LatexWalker(value).get_latex_nodes()
    except Exception:
        return None
    macros: list[str] = []
    envs: list[str] = []

    def walk(ns: Any) -> None:
        for node in ns or []:
            if node is None:
                continue
            if isinstance(node, LatexMacroNode):
                macros.append(node.macroname)
            elif isinstance(node, LatexEnvironmentNode):
                envs.append(node.environmentname.rstrip("*"))
            walk(getattr(node, "nodelist", None))
            argd = getattr(node, "nodeargd", None)
            if argd is not None:
                walk(argd.argnlist)

    walk(nodes)
    if "documentclass" not in macros and "document" not in envs:
        return None
    return {
        "section_count": macros.count("section"),
        "subsection_count": macros.count("subsection"),
        "figure_count": envs.count("figure"),
        "table_count": envs.count("table"),
        "equation_count": envs.count("equation"),
        "citation_count": sum(1 for m in macros
                              if m.startswith("cite")),
        "has_title": "title" in macros,
        "has_author": "author" in macros,
    }
