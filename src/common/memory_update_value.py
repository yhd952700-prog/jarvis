"""Memory write operation judgement (Mem0 audit 2026-12-29).

Mem0 (mem0ai/mem0, Apache-2.0) made ADD/UPDATE/DELETE/NOOP the
memory-write vocabulary, then moved its open-source line to
single-pass ADD-only accumulation with hash dedup. Jarvis had no
write-operation authority: an extracted fact could overwrite or
delete a memory in another Space, and duplicate facts could pile
up. This module is the sole authority: exact operations only,
scope (space, owner) is binding not advisory metadata, UPDATE and
DELETE need a same-scope target, DELETE needs exact confirmation,
ADD dedups by content hash, NOOP and garbage never apply.
Design learned from Mem0; no code copied.
"""
from __future__ import annotations

OPERATIONS = ("ADD", "UPDATE", "DELETE", "NOOP")
_MAX_ID = 200


def judged_memory_operation(value):
    """Exact 'ADD'/'UPDATE'/'DELETE'/'NOOP' or None.

    Case, whitespace and fullwidth variants read None, never a
    guessed operation.
    """
    if type(value) is str and value in OPERATIONS:
        return value
    return None


def _exact_id(value):
    return (type(value) is str and 0 < len(value) <= _MAX_ID
            and value.strip() == value)


def _exact_scope(scope):
    return (type(scope) is tuple and len(scope) == 2
            and _exact_id(scope[0]) and _exact_id(scope[1]))


def memory_write_may_apply(operation, *, scope, target_scope=None,
                           target_id=None, confirmed=None,
                           content_hash=None, existing_hashes=None):
    """True only when the judged write may apply in its scope."""
    op = judged_memory_operation(operation)
    if op is None or op == "NOOP" or not _exact_scope(scope):
        return False
    if op == "ADD":
        if not _exact_id(content_hash):
            return False
        if type(existing_hashes) not in (list, tuple, set, frozenset):
            return False
        return content_hash not in existing_hashes
    # UPDATE / DELETE act on an existing memory in the same scope.
    if not _exact_scope(target_scope) or target_scope != scope:
        return False
    if not _exact_id(target_id):
        return False
    if op == "DELETE":
        return confirmed is True
    return True
