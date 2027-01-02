"""Tauri status single exit (SBOM winner batch 26).

Tauri (tauri-apps/tauri, Apache-2.0 OR MIT, LICENSE-MIT
verbatim Copyright (c) 2017 - Present Tauri Apps
Contributors; CLI pin @tauri-apps/cli 2.13.1) is a pinned
desktop-shell preset proven whole in the batch 26 Actions
POC (official CLI scaffold + no-bundle build). pywebview
stays the sole shipped desktop shell authority -- Tauri is
not bundled, not installed, and builds no second shell.
This probe never runs tauri; presence via shutil.which.
"""
from __future__ import annotations

import shutil


def tauri_status() -> dict:
    return {
        "provider": "tauri",
        "licence": "Apache-2.0 OR MIT",
        "pinned_version": "2.13.1",
        "installed": shutil.which("tauri") is not None,
        "authority": "desktop shell preset only",
        "note": "status only; pywebview stays sole shipped "
                "desktop shell authority, not run here",
    }


__all__ = ["tauri_status"]
