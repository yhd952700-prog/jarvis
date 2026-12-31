"""Install (skill package) shape judgement sole authority (install-check).

Residual surface after manifest/upgrade/release checks: the skill
package install execution layer (``src/gateway/skill_install.py``)
str()-ed container shapes into literal directory names -- a list
skill_id committed towards ``skills/['x']``, container rel paths
rode the guarded resolver the same way, garbage hash maps hashed
their repr, container origin/format/main/hint rode ``StagedPackage``
into ``manifest_name``, ``overwrite="false"`` overwrote, and
container stage paths crashed with bare ``TypeError``.

Entry-path / suffix / limit judgement stays with the TS
skill-package core (sole authority there); this module only judges
the Python-side shapes the execution layer itself consumes.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

__all__ = [
    "install_bytes",
    "install_entrypoints",
    "install_hashes",
    "install_text",
]

_HEX64_RE = re.compile(r"[0-9a-f]{64}\Z")
_MAX_TEXT = 4096


def install_text(value: Any, *, allow_empty: bool = False) -> Optional[str]:
    """True bounded single-line text; container/bool/control never.

    Surrogates are refused too: they cannot round-trip through the
    filesystem or JSON registries the install layer writes.
    """
    if type(value) is not str:
        return None
    if len(value) > _MAX_TEXT:
        return None
    if allow_empty is not True and not value.strip():
        return None
    for ch in value:
        code = ord(ch)
        if code < 0x20 or code == 0x7F or 0xD800 <= code <= 0xDFFF:
            return None
    return value


def install_bytes(value: Any) -> Optional[bytes]:
    """True bytes payload; str/container never reach zip/write sinks."""
    if isinstance(value, bytes):
        return value
    if isinstance(value, (bytearray, memoryview)):
        return bytes(value)
    return None


def install_hashes(value: Any) -> Optional[Dict[str, str]]:
    """Rel-path -> sha256 hex map; garbage never repr-hashes."""
    if not isinstance(value, dict):
        return None
    out: Dict[str, str] = {}
    for rel, digest in dict.items(value):
        if install_text(rel) is None:
            return None
        if not isinstance(digest, str) or not _HEX64_RE.fullmatch(digest):
            return None
        out[rel] = digest
    return out


def install_entrypoints(value: Any) -> Optional[List[Dict[str, Any]]]:
    """Entrypoint declarations: list of dicts with true-text script.

    Returns the caller's own dicts (finalize binds ``script_sha256``
    into them by contract); only the shape is judged here.
    """
    if value is None:
        return []
    if type(value) is not list:
        return None
    for entry in value:
        if type(entry) is not dict:
            return None
        if install_text(entry.get("script")) is None:
            return None
    return value
