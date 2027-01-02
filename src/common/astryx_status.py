"""astryx status single exit (SBOM batch 31).

@astryxdesign/core 0.7.37 (meta/astryx, MIT verbatim npm
tarball LICENSE in @astryxdesign/cli Copyright (c) 2026
Meta Platforms, Inc.; core/theme-neutral/cli sha512
integrity pinned in scripts/astryx_caddy_poc.py; lab
unpublished and charts/vega canary-only never taken) is
proven whole in the batch 31 Actions POC (Theme neutral
dark mode, Button/Badge/Card rendered in jsdom, click
run, CLI component list). Division: locked workbench
stays sole shipped UI authority and
render_value.judged_design_system_component stays sole
shipped design-component judgement -- astryx is a queue
class-2 pinned preset only, not a frontend dependency,
not bundled, src zero astryx import, React 19 peer not
adopted by the shipped frontend. This exit only reports
status; it never installs or runs astryx. Installing it
and any wiring needs Hughes approval.
"""
from __future__ import annotations

from typing import Any, Dict

from src.common.policy_value import cli_tool_status

__all__ = ["astryx_status"]


def astryx_status() -> Dict[str, Any]:
    return cli_tool_status(
        'astryx', 'MIT', '0.7.37', 'astryx',
        'status only; design-system preset, locked '
        'workbench stays sole UI authority and render_value '
        'stays sole component judgement, lab/canary not '
        'taken, wiring needs QG/Hughes ruling')
