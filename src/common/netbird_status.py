"""NetBird status single exit (SBOM winner batch 26).

NetBird client (netbirdio/netbird, BSD-3-Clause verbatim
Copyright (c) 2022-2026 NetBird GmbH & AUTHORS; pin
v0.86.1, linux amd64 tarball sha256 pinned in
tools-verify) is a pinned mesh-VPN client preset proven
whole in the batch 26 Actions POC (official client binary
version/help surface). Licence boundary read first: the
management/, signal/, relay/ and combined/ directories
are AGPLv3 -- no NetBird server is bundled, run, or made
a mesh authority; joining a real mesh needs Hughes
approval and his own setup key. This probe never runs
netbird; presence via shutil.which.
"""
from __future__ import annotations

import shutil


def netbird_status() -> dict:
    return {
        "provider": "netbird",
        "licence": "BSD-3-Clause (client); server AGPLv3 "
                   "excluded",
        "pinned_version": "0.86.1",
        "installed": shutil.which("netbird") is not None,
        "authority": "mesh client preset only",
        "note": "status only; no server bundled or run, "
                "no mesh joined, not run here",
    }


__all__ = ["netbird_status"]
