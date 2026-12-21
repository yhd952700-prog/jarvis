"""Random UUID string sole authority (backend-five16).

``str(uuid.uuid4())`` was copied as gen_uuid / create_correlation_id /
new_execution_id / _new_id. One implementation; callers keep their
domain name as an alias. permission_center ``_uuid`` is the PC
verification surface and is deliberately not folded in here.
"""

from __future__ import annotations

import uuid


def new_uuid() -> str:
    """Generate a new random UUID string."""
    return str(uuid.uuid4())


def prefixed_id(prefix: str, length: int = 12) -> str:
    """``{prefix}_{uuid4 hex 前 length 位}`` 唯一权威（backend-five17）。

    此前 ai.team_store / tasks.routines / tasks.teach /
    workflow.store 各写一份。
    """
    return f"{prefix}_{uuid.uuid4().hex[:length]}"
