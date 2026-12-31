"""Hosts-text summary single exit, backed by python-hosts (wiring80).

python-hosts (MIT) is the sole hosts-file parsing authority (see
``src/documents/hosts_job.py``); this module only exposes that parse
as a daily entry: paste hosts text, learn its address/hostname
entries. Nothing is ever written to any system hosts file, and
comments are stripped and never returned, so notes or tokens in a
comment cannot leak. python-hosts silently drops invalid lines, so
a fail-closed line-count check rejects text it could not fully
parse. Non-str/oversized/unparseable input returns None.
"""
from __future__ import annotations

import os
import re
import tempfile
from typing import Any, Optional

from python_hosts import Hosts

__all__ = ["summarize_hosts"]

MAX_CHARS = 200_000
MAX_ENTRIES = 500
_HOST = re.compile(
    r"^[A-Za-z0-9]([A-Za-z0-9-]*[A-Za-z0-9])?"
    r"(\.[A-Za-z0-9]([A-Za-z0-9-]*[A-Za-z0-9])?)*$")


def summarize_hosts(value: object) -> Optional[dict[str, Any]]:
    """Address/hostname entries of pasted hosts text, or None."""
    if not isinstance(value, str) or not value.strip():
        return None
    if len(value) > MAX_CHARS:
        return None
    expected = sum(1 for line in value.splitlines()
                   if line.split("#", 1)[0].strip())
    if not expected or expected > MAX_ENTRIES:
        return None
    fd, tmp = tempfile.mkstemp(prefix="jarvis-hosts-", suffix=".hosts")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(value)
        parsed = [entry for entry in Hosts(path=tmp).entries
                  if entry.entry_type in ("ipv4", "ipv6")]
    except Exception:
        return None
    finally:
        try:
            os.unlink(tmp)
        except OSError:
            pass
    if len(parsed) != expected:
        return None
    entries: list[dict[str, Any]] = []
    for entry in parsed:
        names = list(entry.names or [])
        if not names or not all(_HOST.match(name) for name in names):
            return None
        entries.append({"address": str(entry.address),
                        "family": entry.entry_type,
                        "hostnames": names})
    if not entries:
        return None
    return {"entries": entries, "entry_count": len(entries)}
