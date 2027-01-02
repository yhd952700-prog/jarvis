"""caveman status single exit (SBOM batch 32).

@caveman-ai/cli 5.1.0 (JuliusBrussee/caveman, Apache-2.0
verbatim npm tarball LICENSE, NOTICE Copyright 2026
Julius Brussee; LICENSING.md everything in repo
Apache-2.0 from 3.0.0, Caveman Cloud hosted service
separate commercial never taken; sha512 integrity
pinned in scripts/caveman_conductor_poc.py) is proven
whole in the batch 32 Actions POC (version JSON, help,
status, tools catalogue, setup --install companion
binaries checksum-verified, toon encode/decode
round-trip, compress metering, unknown command
refused). Division: context_value.judged_compression
stays sole shipped compression-fidelity judgement and
shipped context handling stays sole authority --
caveman is a queue class-2 pinned preset only, not
bundled, no proxy rewriting of agent traffic, no login
harvesting, no cloud, src zero caveman import. This
exit only reports status; it never runs caveman.
Installing it and any wiring needs Hughes approval.
"""
from __future__ import annotations

from typing import Any, Dict

from src.common.policy_value import cli_tool_status

__all__ = ["caveman_status"]


def caveman_status() -> Dict[str, Any]:
    return cli_tool_status(
        'caveman', 'Apache-2.0', '5.1.0', 'caveman',
        'status only; context-compression preset, '
        'context_value stays sole compression-fidelity '
        'judgement, no proxy rewriting or cloud, wiring '
        'needs QG/Hughes ruling')
