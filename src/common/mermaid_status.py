"""mermaid status single exit (SBOM batch 36).

mermaid 13.0.0 (mermaid-js/mermaid, MIT verbatim npm
tarball LICENSE "The MIT License (MIT), Copyright (c)
2014 - 2026 Knut Sveidqvist", npm sha512 integrity
pinned in scripts/loguru_mermaid_poc.py; hosted
Mermaid Chart never taken) is proven whole in the
batch 36 Actions POC (jsdom initialize strict, parse
flowchart + sequence, detectType, render SVG with node
labels, invalid diagram parse rejects). Division:
locked workbench stays sole shipped UI authority and
render_value stays sole design-component judgement --
mermaid is a queue class-2 pinned preset only, not
bundled, no frontend dependency, no second diagram
authority, src zero mermaid import. This exit only
reports status; it never runs mermaid. Installing it
and any wiring needs Hughes approval.
"""
from __future__ import annotations

from typing import Any, Dict

from src.common.policy_value import cli_tool_status

__all__ = ["mermaid_status"]


def mermaid_status() -> Dict[str, Any]:
    return cli_tool_status(
        'mermaid', 'MIT', '13.0.0', 'mermaid',
        'status only; diagram preset, locked workbench '
        'stays sole UI authority, render_value sole '
        'design-component judgement, wiring needs '
        'QG/Hughes ruling')
