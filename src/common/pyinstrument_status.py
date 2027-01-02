"""pyinstrument status single exit (SBOM batch 39).

pyinstrument 5.1.4 (joerick/pyinstrument, BSD-3-Clause
verbatim wheel LICENSE "Copyright (c) 2014-2020, Joe
Rickerby and contributors", wheel sha256 pinned in the
batch 39 POC) is proven whole in the batch 39 Actions
POC (Profiler over a busy function, text report names
it with Samples, HTML report renders). Division:
shipped performance/observability gates stay sole
performance judgement authority -- queue class-2 pinned
preset only, not bundled, no profiling of shipped code
paths, src zero import. This exit only reports status;
it never runs pyinstrument. Wiring needs Hughes
approval.
"""
from __future__ import annotations

from typing import Any, Dict

from src.common.policy_value import cli_tool_status

__all__ = ["pyinstrument_status"]


def pyinstrument_status() -> Dict[str, Any]:
    return cli_tool_status(
        'pyinstrument', 'BSD-3-Clause', '5.1.4',
        'pyinstrument',
        'status only; profiler preset, shipped performance '
        'gates stay sole performance judgement authority, '
        'wiring needs QG/Hughes ruling')
