"""File SHA-256 single exit: Go engine sole authority.

Replaces six handwritten copies (install_manifest, selfupgrade,
upgrade downloader, skill install/runtime, backup commands).
Streaming in Go stdlib; large files never load into memory.
System files carry the ``system`` envelope; Space-owned files
pass their real ``space_id`` so cross-Space envelopes reject.
"""

from __future__ import annotations

from pathlib import Path

from .go_engine import call


def sha256_file(path: str | Path, *, space_id: str = "system") -> str:
    result = call(
        "file.sha256",
        {"path": str(Path(path).resolve())},
        space_id=space_id,
    )
    return str(result["sha256"])
