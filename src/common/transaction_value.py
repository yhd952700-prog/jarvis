"""Write-transaction rollback judgement (transaction-check).

Hand-rolled ``BEGIN IMMEDIATE`` sites used to run a bare
``execute("ROLLBACK")`` in their ``except`` block. When the body had
already COMMITted and then raised (view building, cancel signalling),
the rollback itself raised ``OperationalError: cannot rollback - no
transaction is active`` and masked the real error. This module is the
single authority: roll back only a transaction that is actually open,
and never raise from the rollback path.
"""
from __future__ import annotations

__all__ = ["rollback_quietly"]


def rollback_quietly(conn) -> None:
    """Roll back ``conn`` iff a transaction is open; never raise.

    Garbage connections (None, containers, objects without the sqlite
    shape) are a no-op rather than a second crash on the error path.
    """
    try:
        if getattr(conn, "in_transaction", False) is not True:
            return
        execute = getattr(conn, "execute", None)
        if callable(execute):
            execute("ROLLBACK")
            return
        rollback = getattr(conn, "rollback", None)
        if callable(rollback):
            rollback()
    except Exception:  # noqa: BLE001 - rollback must not mask the cause
        pass
