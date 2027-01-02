"""msgspec status single exit (SBOM batch 28).

msgspec 0.23.0 (msgspec/msgspec, BSD-3-Clause verbatim
Copyright (c) 2021, Jim Crist-Harif in the wheel LICENSE;
Beta classifier; hash-pinned wheel closure in
packaging/ci-serialization-asyncio-poc-requirements.txt)
is proven whole in the batch 28 Actions POC (Struct,
json Encoder/Decoder, msgpack, convert/to_builtins,
ValidationError fail-closed, stdlib json cross-check).
Division: src/common/json_codec.py (pydantic-core) stays
the sole shipped JSON authority and pydantic stays the
validation authority -- msgspec is a queue class-3
duplicate loser proven whole, never promoted to a second
serialization authority, src zero msgspec import. This
probe never imports msgspec; presence via find_spec.
"""
from __future__ import annotations

import importlib.util


def msgspec_status() -> dict:
    try:
        installed = importlib.util.find_spec(
            "msgspec") is not None
    except (ImportError, ValueError):
        installed = False
    return {
        "provider": "msgspec",
        "licence": "BSD-3-Clause",
        "pinned_version": "0.23.0",
        "installed": installed,
        "authority": "serialization preset only",
        "note": "status only; json_codec pydantic-core "
                "stays sole JSON authority, class-3 loser "
                "not promoted, not imported here",
    }


__all__ = ["msgspec_status"]
