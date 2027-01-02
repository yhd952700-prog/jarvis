"""open-code-review status single exit (SBOM batch 38).

Open Code Review v1.15.7 at pinned commit
1781368811e4f3f99ba2af81f01c6e144da7007b
(alibaba/open-code-review, Apache-2.0 verbatim LICENSE
"Apache License, Version 2.0, January 2004" read at
the pin) is proven whole in the batch 38 Actions POC
(1530 files fetched whole, 658 Go files, official
Node launcher/version tests pass, no LLM/review/
outbound run). Division: shipped agent_value
judged_code_review_run stays sole code-review
admission authority and the approval gate stays sole
outbound authority -- repo-supplied rules never
trusted, auto-posting review comments never taken;
queue class-2 pinned preset only, not bundled, src
zero import. This exit only reports status; it never
runs open-code-review. Wiring needs Hughes approval.
"""
from __future__ import annotations

from typing import Any, Dict

from src.common.policy_value import cli_tool_status

__all__ = ["open_code_review_status"]


def open_code_review_status() -> Dict[str, Any]:
    return cli_tool_status(
        'open-code-review', 'Apache-2.0', '1.15.7',
        'open-code-review',
        'status only; code-review preset, agent_value '
        'judged_code_review_run stays sole review '
        'admission, approval gate sole outbound '
        'authority, wiring needs QG/Hughes ruling')
