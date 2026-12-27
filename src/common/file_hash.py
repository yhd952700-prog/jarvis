"""File SHA-256 single exit: Go engine sole authority.

Replaces six handwritten copies (install_manifest, selfupgrade,
upgrade downloader, skill install/runtime, backup commands).
Streaming in Go stdlib; large files never load into memory.
System files carry the ``system`` envelope; Space-owned files
pass their real ``space_id`` so cross-Space envelopes reject.
"""

from __future__ import annotations

import re
from pathlib import Path

from .engine_value import engine_sha256
from .go_engine import GoEngineUnavailable, call


_SPACE_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}")


def sha256_file(path: str | Path, *, space_id: str = "system") -> str:
    if not isinstance(path, (str, Path)) or not str(path).strip():
        raise GoEngineUnavailable("文件路径形状不合法，fail-closed。")
    # Garbage space identity must never ride into the engine
    # envelope as a repr (hash-check).
    if not isinstance(space_id, str) or not _SPACE_RE.fullmatch(space_id):
        raise GoEngineUnavailable("空间标识形状不合法，fail-closed。")
    result = call(
        "file.sha256",
        {"path": str(Path(path).resolve())},
        space_id=space_id,
    )
    digest = engine_sha256(result)
    if digest is None:
        raise GoEngineUnavailable("Go 引擎哈希结果形状不合法，fail-closed。")
    return digest
