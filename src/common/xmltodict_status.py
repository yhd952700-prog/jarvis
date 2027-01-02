"""xmltodict status single exit (SBOM batch 41).

xmltodict 1.1.1 (MIT verbatim wheel licenses/LICENSE
"Copyright (C) 2012 Martin Blech and individual
contributors." + "Permission is hereby granted, free
of charge", wheel sha256 pinned in the batch 41 POC)
is proven whole in the batch 41 Actions POC (parse
with attributes/repeated elements, unparse
round-trip, force_list, malformed XML rejected).
Division: shipped xml_parse (hardened lxml) stays
sole shipped XML parsing authority -- queue class-2
pinned preset only, not bundled, no second XML
authority, src zero import. This exit only reports
status; it never runs xmltodict. Wiring needs Hughes
approval.
"""
from __future__ import annotations

from typing import Any, Dict

from src.common.policy_value import cli_tool_status

__all__ = ["xmltodict_status"]


def xmltodict_status() -> Dict[str, Any]:
    return cli_tool_status(
        'xmltodict', 'MIT', '1.1.1',
        'xmltodict',
        'status only; xml-dict preset, xml_parse stays '
        'sole shipped XML parsing authority, wiring '
        'needs QG/Hughes ruling')
