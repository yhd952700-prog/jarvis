"""aiofiles status single exit (SBOM batch 28).

aiofiles 25.1.0 (Tinche/aiofiles, Apache-2.0 verbatim in
the wheel LICENSE, NOTICE Copyright 2016 Tin Tvrtkovic;
hash-pinned in
packaging/ci-serialization-asyncio-poc-requirements.txt,
also in uv.lock as a transitive dependency) is proven
whole in the batch 28 Actions POC (async open write/read,
async line iteration, seek/tell, aiofiles.ospath,
aiofiles.tempfile, sync pathlib cross-check). Division:
sync pathlib + src/common/atomic_write.py stay the
shipped file authority -- aiofiles is a queue class-2
async-io preset only, src zero aiofiles import, async
wiring needs QG/Hughes ruling. This probe never imports
aiofiles; presence via find_spec.
"""
from __future__ import annotations

import importlib.util


def aiofiles_status() -> dict:
    try:
        installed = importlib.util.find_spec(
            "aiofiles") is not None
    except (ImportError, ValueError):
        installed = False
    return {
        "provider": "aiofiles",
        "licence": "Apache-2.0",
        "pinned_version": "25.1.0",
        "installed": installed,
        "authority": "async-io preset only",
        "note": "status only; sync pathlib + atomic_write "
                "stay shipped file authority, not "
                "imported here",
    }


__all__ = ["aiofiles_status"]
