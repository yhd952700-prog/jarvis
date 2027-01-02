"""Google Workspace CLI status single exit (SBOM batch 27).

google-workspace-cli (googleworkspace/cli, Apache-2.0
verbatim in the release tarball LICENSE; pin v0.22.5,
linux x86_64 gnu tarball sha256 de78ecdb pinned in
tools-verify) is a pinned connect-apps preset proven whole
in the batch 27 Actions POC (official binary version/help,
drive+gmail schema introspection, auth status none,
unauthenticated call fail-closed 401). It is a community
project, not an officially supported Google product.
Division: src/integrations/connect_apps.py +
connection_center stay the sole connection/credential
authority -- gws is never a second credential store and
no Hughes Google credential is read here. Real Workspace
data needs Hughes OAuth approval, NOT_VERIFIED. This
probe never runs gws; presence via shutil.which.
"""
from __future__ import annotations

import shutil


def gws_status() -> dict:
    return {
        "provider": "google-workspace-cli",
        "licence": "Apache-2.0",
        "pinned_version": "0.22.5",
        "installed": shutil.which("gws") is not None,
        "authority": "connect-apps preset only",
        "note": "status only; connect_apps stays sole "
                "connection/credential authority, no "
                "credential read, not run here",
    }


__all__ = ["gws_status"]
