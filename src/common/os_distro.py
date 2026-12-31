"""OS distribution identification single exit, backed by distro (Apache-2.0).

distro is the sole authority for Linux distribution identification
(os-release parsing) in Jarvis; callers must not import distro
elsewhere and must not hand-parse /etc/os-release. platform_dirs
stays the directory authority, system_metrics the metrics authority;
this exit only names the distribution. Fail-closed: non-text,
empty, oversized or unrecognisable input returns None, never raises.
Daily entry (workbench) is still owed -- this exit alone is not a
user-facing completion.
"""
from __future__ import annotations

import os
import tempfile

import distro

__all__ = ["os_distro_info", "parse_os_release"]

_MAX_TEXT = 100_000


def _info(dist: distro.LinuxDistribution) -> dict | None:
    try:
        info = {
            "id": dist.id() or "",
            "name": dist.name() or "",
            "version": dist.version() or "",
            "like": dist.like() or "",
            "codename": dist.codename() or "",
        }
    except Exception:
        return None
    if not info["id"] and not info["name"]:
        return None
    return info


def os_distro_info() -> dict | None:
    """Current machine's distribution, or None if unidentifiable."""
    try:
        return _info(distro.LinuxDistribution(include_lsb=False))
    except Exception:
        return None


def parse_os_release(text: object) -> dict | None:
    """Parse os-release text via distro, or None. Input not mutated."""
    if not isinstance(text, str) or not text.strip():
        return None
    if len(text) > _MAX_TEXT:
        return None
    path = None
    try:
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", delete=False
        ) as handle:
            handle.write(text)
            path = handle.name
        return _info(
            distro.LinuxDistribution(
                os_release_file=path, include_lsb=False,
                include_uname=False,
            )
        )
    except Exception:
        return None
    finally:
        if path:
            try:
                os.unlink(path)
            except OSError:
                pass
