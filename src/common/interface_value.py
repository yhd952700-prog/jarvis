"""World-interface judgement (interface check 2026-12-28).

Single authority for adapter/action identity, filesystem request
shape and verdict exactness on the WorldInterface face.  Probe-
proven before this authority: an evil ``str`` subclass whose
``__eq__`` answers True validated as ``shell.run``, duplicate
registration silently replaced the bounded filesystem adapter, a
fake ``shell`` adapter observed around the broker pipeline, a
missing path wrote a file literally named ``"None"`` and read
success, garbage verdicts rode ``verify``, and filesystem
read/write were unbounded and type-unsafe (bad content created
directories before crashing).

Exact types only; garbage never str()-ifies into an identity.
``shell`` is a reserved adapter name: the broker pipeline is its
sole face, no adapter object may claim it.
"""
from __future__ import annotations

import re
from typing import Any, Optional, Tuple
from src.common.policy_value import true_bool as _true_bool
from src.common.policy_value import FORMAT_PRIVATE_UNASSIGNED_CATEGORIES
verdict_is_true = _true_bool  # sole authority: policy_value.true_bool (ci-other-cluster-a21)

#: Bounded filesystem payloads on the world-interface face.
MAX_READ_BYTES = 16 * 1024 * 1024
MAX_WRITE_CHARS = 16 * 1024 * 1024
MAX_LIST_ENTRIES = 10000
MAX_PATH_CHARS = 4096

RESERVED_ADAPTERS = frozenset({"shell"})

_TOKEN = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}\Z")


def adapter_name_or_none(value: Any) -> Optional[str]:
    """Registrable adapter name; reserved/garbage/shadow refuse."""
    if type(value) is not str or _TOKEN.fullmatch(value) is None:
        return None
    if value in RESERVED_ADAPTERS:
        return None
    return value


def action_or_none(value: Any) -> Optional[str]:
    """Exact bounded action token, or None for garbage/evil-eq."""
    if type(value) is not str or _TOKEN.fullmatch(value) is None:
        return None
    return value


def request_identity_or_none(request: Any) -> Optional[Tuple[str, str]]:
    """(adapter, action) exact identity of a world request.

    ``shell`` is a valid request adapter (broker route) even
    though no adapter object may register under that name.
    """
    adapter = getattr(request, "adapter", None)
    action = action_or_none(getattr(request, "action", None))
    if action is None or type(adapter) is not str:
        return None
    if adapter != "shell" and adapter_name_or_none(adapter) is None:
        return None
    return adapter, action


def params_or_none(request: Any) -> Optional[dict]:
    params = getattr(request, "params", None)
    return params if type(params) is dict else None


def path_or_none(value: Any) -> Optional[str]:
    """Exact bounded non-empty path; missing never reads "None"."""
    if type(value) is not str or not value \
            or len(value) > MAX_PATH_CHARS or "\x00" in value:
        return None
    return value


def content_or_none(value: Any) -> Optional[str]:
    """Exact bounded write content; judged before side effects."""
    if type(value) is not str or len(value) > MAX_WRITE_CHARS:
        return None
    return value


def judged_root(value: Any) -> Tuple[bool, Optional[str]]:
    """Filesystem root judgement (filesystem-check-b).

    ``(True, None)`` is the historical unbounded root;
    ``(True, root)`` a bounded exact root; ``(False, None)``
    garbage.  An empty root used to fall back to the default
    workspace root (a different boundary than configured) and
    garbage roots crashed the resolve face.
    """
    if value is None:
        return True, None
    if type(value) is not str or not value.strip() \
            or len(value) > MAX_PATH_CHARS or "\x00" in value:
        return False, None
    return True, value


def params_keys_ok(params: Any, allowed: frozenset) -> bool:
    """Exact params key set; shadow/extra keys never ride.

    A shadow ``PATH`` beside the judged ``path`` was silently
    ignored on the filesystem face (filesystem-check-b) — one
    field, one identity, whole request refused.
    """
    return type(params) is dict and set(params) <= allowed


def entry_name_judged(name: Any) -> str:
    """Directory entry name safe to present (filesystem-check-b).

    Secret-shaped or invisible-decorated names are masked;
    ordinary names (incl. café / emoji) keep.
    """
    if type(name) is not str or not name:
        return "[redacted]"
    import unicodedata

    if any(unicodedata.category(ch) in FORMAT_PRIVATE_UNASSIGNED_CATEGORIES
           for ch in name):
        return "[redacted]"
    from src.common.distill_value import secret_shaped

    return "[redacted]" if secret_shaped(name) else name
